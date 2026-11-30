#!/usr/bin/env bash
# ============================================================
# setup-lilishop.sh —— 在 Ubuntu 服务器上执行（由 build-deploy.sh 自动触发，也可手动跑）
# 作用：环境检查 → 首次导库 → 部署 jar+systemd → 部署前端 dist → 输出 Nginx 指引 → 健康检查
# 幂等：可重复执行；已有数据不会被覆盖
# ============================================================
set -euo pipefail

REL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"   # release 解压目录
CONF="$REL/deploy.conf"
declare SSH_HOST SSH_PORT SSH_USER API_DOMAIN MANAGE_DOMAIN SELLER_DOMAIN PC_DOMAIN \
        MYSQL_HOST MYSQL_PORT MYSQL_DB MYSQL_USER MYSQL_PASSWORD REDIS_HOST REDIS_PORT REDIS_PASSWORD \
        REDIS_CONTAINER REDIS_IMAGE \
        INSTALL_ROOT WWW_ROOT JAVA_BIN JVM_XMX
# shellcheck disable=SC1090
source "$CONF"

MODE="all"; [ "${1:-}" = "--mode" ] && MODE="${2:-all}"

log()  { printf "\033[36m[setup]\033[0m %s\n" "$*"; }
warn() { printf "\033[33m[WARN]\033[0m %s\n" "$*"; }
die()  { printf "\033[31m[ERROR]\033[0m %s\n" "$*" >&2; exit 1; }

# ---------- 探测宝塔 MySQL 客户端 ----------
find_mysql() {
  for m in /www/server/mysql/bin/mysql /usr/bin/mysql /usr/local/bin/mysql; do
    [ -x "$m" ] && { echo "$m"; return; }
  done; echo ""; }

MYSQL_BIN=$(find_mysql)
MYSQL() { "$MYSQL_BIN" -h"${MYSQL_HOST}" -P"${MYSQL_PORT}" -u"${MYSQL_USER}" -p"${MYSQL_PASSWORD}" --default-character-set=utf8mb4 "$@"; }

# ---------- Docker 专用 Redis ----------
deploy_redis() {
  log "部署专用 Redis（Docker：$REDIS_CONTAINER -> 127.0.0.1:$REDIS_PORT）..."
  if docker inspect "$REDIS_CONTAINER" >/dev/null 2>&1; then
    # 已存在：确保在运行
    if [ "$(docker inspect -f '{{.State.Running}}' "$REDIS_CONTAINER")" = "true" ]; then
      log "容器 $REDIS_CONTAINER 已在运行，跳过"
    else
      docker start "$REDIS_CONTAINER"
      log "容器已存在，已启动"
    fi
  else
    [ -n "${REDIS_PASSWORD:-}" ] && [ "$REDIS_PASSWORD" != "改成lilishop专用Redis密码" ] \
      || die "请先在 deploy.conf 设置 REDIS_PASSWORD（Docker Redis 必须设密码）"
    mkdir -p "$INSTALL_ROOT/redis-data"
    docker run -d \
      --name "$REDIS_CONTAINER" \
      --restart unless-stopped \
      -p 127.0.0.1:"$REDIS_PORT":6379 \
      -v "$INSTALL_ROOT/redis-data":/data \
      "$REDIS_IMAGE" \
      redis-server --appendonly yes --requirepass "$REDIS_PASSWORD"
    log "Docker Redis 已创建（数据持久化到 $INSTALL_ROOT/redis-data）"
  fi
  # 连通性验证
  sleep 2
  docker exec "$REDIS_CONTAINER" redis-cli -a "$REDIS_PASSWORD" --no-auth-warning ping 2>/dev/null | grep -q PONG \
    || die "Docker Redis 连通失败，查看日志: docker logs $REDIS_CONTAINER"
}

# ---------- 1. 环境检查 ----------
[ "$(id -u)" = 0 ] || die "请用 root 执行"
log "环境检查..."
[ -x "$JAVA_BIN" ] || die "未找到 JDK21（$JAVA_BIN）。请先: apt update && apt install -y openjdk-21-jdk"
"$JAVA_BIN" -version 2>&1 | grep -q 'version "21' || die "$JAVA_BIN 不是 JDK21"
[ -n "$MYSQL_BIN" ] || die "未找到 mysql 客户端（宝塔: /www/server/mysql/bin/mysql）"
command -v docker >/dev/null 2>&1 \
  || die "未安装 Docker。请先安装（任选其一）：
  ① 宝塔面板 -> Docker -> 安装
  ② curl -fsSL https://get.docker.com | bash -s docker --mirror Aliyun"
MYSQL -e "SELECT 1" >/dev/null 2>&1 || die "MySQL 连接失败（检查 deploy.conf 的账号密码）"
log "环境 OK（JDK21 / MySQL / Docker）"

# ---------- 2. 目录 ----------
mkdir -p "$INSTALL_ROOT"/{manager-api,buyer-api,im-api,data/uploads,logs,backup}

# ---------- 3. 首次导库（幂等：表数>=180 视为已初始化）----------
init_db() {
  local TABLES
  TABLES=$(MYSQL -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='${MYSQL_DB}';" 2>/dev/null || echo 0)
  if [ "$TABLES" -ge 180 ]; then
    log "库 ${MYSQL_DB} 已有 ${TABLES} 张表，跳过初始化"
  else
    log "首次初始化数据库（全量 dump + patches + 生产修正）..."
    MYSQL -e "CREATE DATABASE IF NOT EXISTS \`${MYSQL_DB}\` DEFAULT CHARACTER SET utf8mb4;"
    MYSQL "$MYSQL_DB" < "$REL/sql/lilishop.sql"
    for f in $(ls "$REL/sql/patches/"*.sql 2>/dev/null | sort); do
      log "  patch: $(basename "$f")"
      MYSQL "$MYSQL_DB" < "$f" 2>/dev/null || warn "patch $f 有报错（多为幂等跳过，可忽略）"
    done
  fi
  # 生产修正每次都执行（幂等：OSS/验证码URL/密码）
  MYSQL "$MYSQL_DB" < "$REL/sql/prod-patch.sql"
  log "生产修正 SQL 已应用"
  # 滑块验证码图库文件（URL 由 prod-patch 指向 https://api域名/files/verification/...）
  if [ -d "$REL/data/uploads/verification" ]; then
    mkdir -p "$INSTALL_ROOT/data/uploads"
    cp -r "$REL/data/uploads/verification" "$INSTALL_ROOT/data/uploads/"
    log "验证码图库已部署到 $INSTALL_ROOT/data/uploads/verification"
  fi
}

# ---------- 4. 部署后端 ----------
deploy_backend() {
  for m in manager-api buyer-api im-api; do
    if [ -f "$REL/app/$m/app.jar" ]; then
      systemctl stop "lilishop-$m" 2>/dev/null || true
      [ -f "$INSTALL_ROOT/$m/app.jar" ] && cp "$INSTALL_ROOT/$m/app.jar" "$INSTALL_ROOT/backup/$m-$(date +%Y%m%d%H%M).jar"
      cp "$REL/app/$m/app.jar" "$INSTALL_ROOT/$m/app.jar"
    fi
    # 外置配置（jar 同目录 ./config/application.yml 优先于 jar 内配置）
    mkdir -p "$INSTALL_ROOT/$m/config"
    cp "$REL/app-prod.yml" "$INSTALL_ROOT/$m/config/application.yml"
    # systemd（依赖 Docker：专用 Redis 跑在容器里）
    cat > "/etc/systemd/system/lilishop-$m.service" <<EOF
[Unit]
Description=lilishop $m
After=network.target mysql.service docker.service
Wants=docker.service

[Service]
Type=simple
WorkingDirectory=$INSTALL_ROOT/$m
ExecStart=$JAVA_BIN -Xms256m -Xmx$JVM_XMX -jar $INSTALL_ROOT/$m/app.jar
Restart=always
RestartSec=10
StandardOutput=append:$INSTALL_ROOT/logs/$m.log
StandardError=append:$INSTALL_ROOT/logs/$m.err.log

[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload
    systemctl enable "lilishop-$m" >/dev/null 2>&1
    systemctl start "lilishop-$m"
    log "lilishop-$m 已启动（systemd 托管，开机自启）"
  done
}

# ---------- 5. 部署前端 dist 到宝塔站点目录 ----------
deploy_frontend() {
  deploy_one_web() {  # $1=dist目录名 $2=域名
    local DEST="$WWW_ROOT/$2"
    if [ ! -d "$DEST" ]; then
      warn "站点目录 $DEST 不存在（宝塔未建站点 $2 ？）——dist 暂存到 $INSTALL_ROOT/web/$1"
      mkdir -p "$INSTALL_ROOT/web"
      rm -rf "$INSTALL_ROOT/web/$1"; cp -r "$REL/web/$1" "$INSTALL_ROOT/web/$1"
      return
    fi
    mkdir -p "$DEST"
    rm -rf "${DEST:?}"/* 2>/dev/null || true
    cp -r "$REL/web/$1/." "$DEST/"
    log "$1 -> $DEST"
  }
  deploy_one_web manager "$MANAGE_DOMAIN"
  deploy_one_web seller  "$SELLER_DOMAIN"
  deploy_one_web buyer   "$PC_DOMAIN"
}

# ---------- 6. 健康检查 ----------
health_check() {
  log "等待服务就绪（最多 120 秒）..."
  local PORTS=(8887 8888 8885) NAMES=(manager-api buyer-api im-api) i
  for i in $(seq 1 24); do
    local OK=1
    for p in "${PORTS[@]}"; do
      curl -s -m 3 "http://127.0.0.1:$p/actuator/health" 2>/dev/null | grep -q '"UP"' || OK=0
    done
    [ "$OK" = 1 ] && break
    sleep 5
  done
  for idx in 0 1 2; do
    local ST
    ST=$(curl -s -m 3 "http://127.0.0.1:${PORTS[$idx]}/actuator/health" 2>/dev/null || echo "DOWN")
    printf "  %-12s :%s  %s\n" "${NAMES[$idx]}" "${PORTS[$idx]}" "$(echo "$ST" | head -c 60)"
  done
  printf "  %-12s :%s  %s\n" "redis(docker)" "$REDIS_PORT" \
    "$(docker exec "$REDIS_CONTAINER" redis-cli -a "$REDIS_PASSWORD" --no-auth-warning ping 2>/dev/null || echo 'DOWN')"
}

# ---------- main ----------
# Docker Redis 在任何模式下都确保就绪（幂等）
deploy_redis
case "$MODE" in
  backend)  init_db; deploy_backend ;;
  frontend) deploy_frontend ;;
  all)      init_db; deploy_backend; deploy_frontend ;;
esac

health_check

echo
log "================ 后续手动步骤（仅首次）================"
echo "  1) Nginx 反代：宝塔 -> 网站 -> ${API_DOMAIN} -> 设置 -> 配置文件"
echo "     把 $REL/nginx-api.conf 的内容粘贴进 server{...} 内，保存并重载"
echo "  2) 三个静态站点（${MANAGE_DOMAIN}/${SELLER_DOMAIN}/${PC_DOMAIN}）"
echo "     确认「运行目录」为站点根目录、默认文档 index.html"
echo "  3) 验证：https://${MANAGE_DOMAIN} 用 admin/123456 登录平台后台"
echo "  4) 上线后尽快修改默认密码！"
echo "======================================================"
