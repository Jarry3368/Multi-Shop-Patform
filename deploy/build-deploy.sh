#!/usr/bin/env bash
# ============================================================
# build-deploy.sh —— 在本地（Windows Git Bash）执行
# 作用：构建后端 jar + 前端 dist → 生成部署包 → 上传服务器 → 触发远端安装
# 用法：
#   1. 先填写同目录 deploy.conf
#   2. 首次使用先做免密：ssh-copy-id -p $SSH_PORT $SSH_USER@$SSH_HOST
#   3. ./build-deploy.sh          # 完整构建+部署
#      ./build-deploy.sh --backend   # 只更新后端（改了 Java 代码）
#      ./build-deploy.sh --frontend  # 只更新前端（改了 UI 代码）
#      ./build-deploy.sh --dry-run   # 构建预演：只构建+组装，不上传
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$SCRIPT_DIR/deploy.conf"
BACKEND_REPO="E:/BUILD_SOFT_PROJECT/plilishop/lilishop-master/lilishop-master"
UI_REPO="E:/BUILD_SOFT_PROJECT/plilishop/lilishop-ui/lilishop-ui-master"
SQL_DIR="D:/tools/sql"                      # 全量 dump + patches（本地部署时下载的）
MAVEN="D:/tools/maven/bin/mvn"
JDK21="C:/Program Files/Microsoft/jdk-21.0.13.21-hotspot"
OUT="$SCRIPT_DIR/release"

# 读取配置
declare SSH_HOST SSH_PORT SSH_USER API_DOMAIN MANAGE_DOMAIN SELLER_DOMAIN PC_DOMAIN \
        MYSQL_HOST MYSQL_PORT MYSQL_DB MYSQL_USER MYSQL_PASSWORD REDIS_HOST REDIS_PORT REDIS_PASSWORD \
        REDIS_CONTAINER REDIS_IMAGE \
        INSTALL_ROOT WWW_ROOT JAVA_BIN JVM_XMX
# shellcheck disable=SC1090
source "$CONF"
REMOTE_TAR="/tmp/lilishop-release.tar.gz"

MODE="all"; [ "${1:-}" = "--backend" ] && MODE="backend"; [ "${1:-}" = "--frontend" ] && MODE="frontend"
DRYRUN=0; [ "${1:-}" = "--dry-run" ] && DRYRUN=1

log() { printf "\033[36m[deploy]\033[0m %s\n" "$*"; }
die() { printf "\033[31m[ERROR]\033[0m %s\n" "$*" >&2; exit 1; }

[ -d "$BACKEND_REPO" ] || die "后端仓库不存在: $BACKEND_REPO"
[ -d "$UI_REPO" ]      || die "前端仓库不存在: $UI_REPO"
[ -f "$SQL_DIR/lilishop.sql" ] || die "找不到全量 SQL: $SQL_DIR/lilishop.sql（首次部署必须）"
command -v ssh >/dev/null || die "ssh 不可用"

# ---------- 1. 后端构建 ----------
build_backend() {
  log "Maven 打包后端（skipTests）..."
  export JAVA_HOME="$JDK21"
  (cd "$BACKEND_REPO" && "$MAVEN" -q -DskipTests clean package -pl manager-api,buyer-api,im-api -am)
  for m in manager-api buyer-api im-api; do
    JAR=$(ls "$BACKEND_REPO/$m/target/"*.jar 2>/dev/null | grep -v sources || true)
    [ -n "$JAR" ] || die "$m 打包失败"
    mkdir -p "$OUT/app/$m"
    cp "$JAR" "$OUT/app/$m/app.jar"
    log "  $m -> $(basename "$JAR")"
  done
}

# ---------- 2. 前端构建 + 改 config ----------
patch_ui_config() {  # $1=dist目录 $2=要替换的键值对（sed 表达式）
  local f="$1/config.js"
  [ -f "$f" ] || die "未找到 $f"
  sed -i "$2" "$f"
}
build_frontend() {
  log "构建前端 dist（生产模式读取 API_PROD 配置）..."
  # manager（平台后台）
  (cd "$UI_REPO/manager" && pnpm build)
  # seller（商家后台，npm+legacy-peer-deps 环境）
  (cd "$UI_REPO/seller" && npm run build)
  # buyer（PC 商城）
  (cd "$UI_REPO/buyer" && pnpm build)

  log "改写三端 config.js 的 API 地址 -> https://$API_DOMAIN"
  # manager: API_PROD.manager
  patch_ui_config "$UI_REPO/manager/dist" "s#\(manager:[[:space:]]*\)\"[^\"]*\"#\1\"https://$API_DOMAIN\"#"
  # seller: API_DEV/API_PROD 都指过来（避免任何环境判断差异）
  patch_ui_config "$UI_REPO/seller/dist" "s#\(seller:[[:space:]]*\)\"[^\"]*\"#\1\"https://$API_DOMAIN\"#g"
  # buyer: API_PROD.buyer + PC_URL
  patch_ui_config "$UI_REPO/buyer/dist" "s#\(buyer:[[:space:]]*\)\"[^\"]*\"#\1\"https://$API_DOMAIN\"#g"
  grep -q "PC_URL" "$UI_REPO/manager/dist/config.js" && \
    sed -i "s#PC_URL:[[:space:]]*\"[^\"]*\"#PC_URL: \"https://$PC_DOMAIN\"#" "$UI_REPO/manager/dist/config.js"

  rm -rf "$OUT/web"; mkdir -p "$OUT/web"
  cp -r "$UI_REPO/manager/dist" "$OUT/web/manager"
  cp -r "$UI_REPO/seller/dist"  "$OUT/web/seller"
  cp -r "$UI_REPO/buyer/dist"   "$OUT/web/buyer"
  log "三端 dist 就绪"
}

# ---------- 3. 组装部署包 ----------
assemble() {
  log "组装部署包..."
  cp -r "$SCRIPT_DIR/server/." "$OUT/"
  # Windows 写出的脚本可能带 CRLF，Ubuntu 执行会报 '\r' 错误，统一转 LF
  find "$OUT" -maxdepth 1 -name "*.sh" -exec sed -i 's/\r$//' {} +
  [ -f "$OUT/setup-lilishop.sh" ] && sed -i 's/\r$//' "$OUT/setup-lilishop.sh"

  # 生产 SQL 修正（占位符替换成实际域名/路径）
  if [ "$MODE" != "frontend" ]; then
    mkdir -p "$OUT/sql"
    [ -f "$SQL_DIR/lilishop.sql" ] && cp "$SQL_DIR/lilishop.sql" "$OUT/sql/"
    cp -r "$SQL_DIR/patches" "$OUT/sql/patches" 2>/dev/null || true
    sed -e "s#@API_DOMAIN@#$API_DOMAIN#g" -e "s#@INSTALL_ROOT@#$INSTALL_ROOT#g" \
        "$SCRIPT_DIR/server/prod-patch.sql.template" > "$OUT/sql/prod-patch.sql"
    # 滑块验证码图库（li_verification_source 的 URL 指向 /files/verification/...，图片必须随包）
    mkdir -p "$OUT/data/uploads"
    cp -r "$BACKEND_REPO/manager-api/data/uploads/verification" "$OUT/data/uploads/" 2>/dev/null \
      || die "未找到验证码图库 $BACKEND_REPO/manager-api/data/uploads/verification"
  fi

  # 生成服务器端配置（部署时会渲染进各应用 config/application.yml）
  sed -e "s#@MYSQL_HOST@#$MYSQL_HOST#g" -e "s#@MYSQL_PORT@#$MYSQL_PORT#g" \
      -e "s#@MYSQL_DB@#$MYSQL_DB#g"   -e "s#@MYSQL_USER@#$MYSQL_USER#g" \
      -e "s#@MYSQL_PASSWORD@#$MYSQL_PASSWORD#g" \
      -e "s#@REDIS_HOST@#$REDIS_HOST#g" -e "s#@REDIS_PORT@#$REDIS_PORT#g" \
      -e "s#@REDIS_PASSWORD@#$REDIS_PASSWORD#g" \
      "$SCRIPT_DIR/server/application-prod.yml.template" > "$OUT/app-prod.yml"

  # Nginx 片段渲染
  sed -e "s#@INSTALL_ROOT@#$INSTALL_ROOT#g" \
      "$SCRIPT_DIR/server/nginx-api.conf.example" > "$OUT/nginx-api.conf"

  # 远端脚本参数
  cp "$CONF" "$OUT/deploy.conf"
  chmod +x "$OUT/setup-lilishop.sh" 2>/dev/null || true
}

# ---------- 4. 上传 + 触发远端 ----------
upload_and_run() {
  log "打包 tar.gz ..."
  tar -czf "$SCRIPT_DIR/lilishop-release.tar.gz" -C "$OUT" .
  log "上传到 $SSH_USER@$SSH_HOST:$REMOTE_TAR（约 $(du -h "$SCRIPT_DIR/lilishop-release.tar.gz" | cut -f1)）..."
  scp -P "$SSH_PORT" "$SCRIPT_DIR/lilishop-release.tar.gz" "$SSH_USER@$SSH_HOST:$REMOTE_TAR"
  log "触发服务器安装脚本（sudo 执行）..."
  # ubuntu 等非 root 用户：目录创建/解压/安装统一 sudo（腾讯云 ubuntu 默认免密 sudo）
  ssh -p "$SSH_PORT" "$SSH_USER@$SSH_HOST" \
    "sudo mkdir -p $INSTALL_ROOT/release && sudo tar -xzf $REMOTE_TAR -C $INSTALL_ROOT/release && sudo bash $INSTALL_ROOT/release/setup-lilishop.sh --mode $MODE"
  log "完成。服务器上的后续提示（Nginx 片段）请按输出操作。"
}

# ---------- main ----------
rm -rf "$OUT"; mkdir -p "$OUT"
case "$MODE" in
  backend)  build_backend; assemble ;;
  frontend) build_frontend; assemble ;;
  all)      build_backend; build_frontend; assemble ;;
esac

if [ "$DRYRUN" = 1 ]; then
  log "DRY-RUN 预演完成（未上传）。产物：$OUT/"
  log "  app/manager-api/app.jar 等 3 个 jar"
  log "  web/{manager,seller,buyer}/ 三个 dist（config.js 已改指向 https://$API_DOMAIN）"
  log "  sql/（全量+patches+prod-patch）、app-prod.yml、nginx-api.conf、setup-lilishop.sh"
  exit 0
fi
upload_and_run
