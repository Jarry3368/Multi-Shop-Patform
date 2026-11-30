#!/usr/bin/env bash
# ============================================================
# replace-logo.sh —— 三端品牌 LOGO 一键更换（本地 Git Bash 执行）
#
# 用法：
#   ./replace-logo.sh                    # 用 branding/ 下现有图片替换线上
#   ./replace-logo.sh --name "PetSX"     # 同时更新站名 siteName/copyrightOwner
#   ./replace-logo.sh --local-only       # 只更新本地库（不动线上）
#
# 原理：三端 logo/favicon/站名全部由数据库 li_setting.BASE_SETTING 驱动
#   （平台侧边栏 domainLogo、商家端 storeSideLogo、商城 buyerSideLogo + 三个 favicon）
#   图片上传到服务器 /www/lilishop/data/uploads/branding/，经
#   https://api域名/files/branding/... 引用。改库即时生效（后端直查库无缓存）。
#
# 生效方式：商城/商家后台刷新即可；平台后台需退出重新登录（logo 缓存在 localStorage）
# 美术要求：logo.png 横版透明底（约 280×66）、icon.png 方形 256×256
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BR="$SCRIPT_DIR/branding"
# shellcheck disable=SC1090
source "$SCRIPT_DIR/deploy.conf"

SITE_NAME=""; LOCAL_ONLY=0
for a in "$@"; do
  [ "$a" = "--local-only" ] && LOCAL_ONLY=1
  [ "$a" = "--name" ] && NEXT_IS_NAME=1 && continue
  [ "${NEXT_IS_NAME:-0}" = 1 ] && SITE_NAME="$a" && NEXT_IS_NAME=0
done

log()  { printf "\033[36m[logo]\033[0m %s\n" "$*"; }
die()  { printf "\033[31m[ERROR]\033[0m %s\n" "$*" >&2; exit 1; }

for f in logo.png icon.png; do [ -f "$BR/$f" ] || die "缺少 $BR/$f"; done

LOGO_URL="https://${API_DOMAIN}/files/branding/logo.png"
ICON_URL="https://${API_DOMAIN}/files/branding/icon.png"

# BASE_SETTING 的 JSON_SET（MySQL 8 JSON 函数，自动转义）
# 注意：页面装修数据(li_page_data)里写死的官方 OSS logo 也一并 REPLACE（首页 searchHeader 组件等）
SQL="UPDATE li_setting SET setting_value = JSON_SET(setting_value,
  '\$.domainLogo',   '${LOGO_URL}',
  '\$.storeSideLogo','${LOGO_URL}',
  '\$.buyerSideLogo','${LOGO_URL}',
  '\$.domainIcon',   '${ICON_URL}',
  '\$.storeSideIcon','${ICON_URL}',
  '\$.buyerSideIcon','${ICON_URL}'"
[ -n "$SITE_NAME" ] && SQL="$SQL, '\$.siteName', '${SITE_NAME}', '\$.copyrightOwner', '${SITE_NAME}'"
SQL="$SQL) WHERE id='BASE_SETTING';
UPDATE li_page_data SET page_data = REPLACE(page_data, 'https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/logo/logo.png', '${LOGO_URL}');
UPDATE li_page_data SET page_data = REPLACE(page_data, 'https://cdn.pickmall.cn/cdn/logo/logo2.png', '${LOGO_URL}');
SELECT JSON_EXTRACT(setting_value,'\$.buyerSideLogo') AS logo_now FROM li_setting WHERE id='BASE_SETTING';"

if [ "$LOCAL_ONLY" = 1 ]; then
  log "更新本地库..."
  "/c/Program Files/MySQL/MySQL Server 8.4/bin/mysql.exe" -uroot -proot lilishop -e "$SQL" 2>/dev/null
  log "本地库已更新"
  exit 0
fi

log "上传品牌图到服务器..."
ssh -p "$SSH_PORT" "$SSH_USER@$SSH_HOST" "sudo mkdir -p $INSTALL_ROOT/data/uploads/branding"
scp -P "$SSH_PORT" "$BR/logo.png" "$BR/icon.png" "$SSH_USER@$SSH_HOST:/tmp/"
ssh -p "$SSH_PORT" "$SSH_USER@$SSH_HOST" "sudo mv /tmp/logo.png /tmp/icon.png $INSTALL_ROOT/data/uploads/branding/"

log "更新线上 BASE_SETTING..."
ssh -p "$SSH_PORT" "$SSH_USER@$SSH_HOST" "sudo /www/server/mysql/bin/mysql -h${MYSQL_HOST} -u${MYSQL_USER} -p${MYSQL_PASSWORD} ${MYSQL_DB} -e \"${SQL}\"" 2>/dev/null | grep -v Warning

log "完成 ✅"
echo "  生效方式："
echo "   - 商城 $PC_DOMAIN / 商家后台 $SELLER_DOMAIN：浏览器刷新（Ctrl+F5 清缓存）"
echo "   - 平台后台 $MANAGE_DOMAIN：退出登录后重新登录（logo 存 localStorage）"
echo "  以后换 logo：替换 $BR/logo.png 和 icon.png 后重跑本脚本即可（无需重新构建前端）"
