# lilishop 生产部署手册（Ubuntu + 宝塔 + Docker Redis）

## 一、部署架构

```
                      用户浏览器（HTTPS 443）
                            │
                     宝塔 Nginx（统一入口）
     ┌──────────────┬──────┴───────┬──────────────────┐
 admin.域名        store.域名      www.域名          api.域名
 平台后台(静态)     商家后台(静态)   PC商城(静态)       API网关(反代)
     │                │              │          ┌──────┴────────────────┐
 manager/dist     seller/dist     buyer/dist   │ /manager /store → :8887
                                               │ /buyer          → :8888
                                               │ /lili(WS) /seat → :8885
                                               │ /files          → 静态直出
                                               └──────┬────────────────┘
                                                      │ 仅本机回环
        ┌─────────────────────────────────────────────┼─────────────┐
        │                    Ubuntu 服务器              │             │
        │  manager-api(8887) buyer-api(8888) im-api(8885)            │
        │  （systemd 托管，JDK21）                                    │
        │                                                             │
        │  MySQL：宝塔已有实例（127.0.0.1:3306，库 lilishop）           │
        │  Redis：Docker 专用容器（127.0.0.1:16379，与已有 Redis 隔离） │
        └─────────────────────────────────────────────────────────────┘
```

要点：
- **Redis 用独立的 Docker 实例**（容器 `lilishop-redis`，端口 `127.0.0.1:16379`，AOF 持久化，
  数据卷 `/www/lilishop/redis-data`），与服务器上已在使用的 Redis（6379）完全隔离，互不影响。
- MySQL 复用云服务器宝塔已装的实例，只新建一个 `lilishop` 库。
- 三个 Java 服务只监听本机端口，不对公网开放；所有流量经 Nginx HTTPS 反代。

## 二、前置准备（服务器上，一次性）

| # | 事项 | 命令 / 操作 |
|---|---|---|
| 1 | 安装 JDK21 | `apt update && apt install -y openjdk-21-jdk` |
| 2 | 安装 Docker | 宝塔面板 → Docker → 安装；或 `curl -fsSL https://get.docker.com \| bash -s docker --mirror Aliyun` |
| 3 | MySQL 建库建账号 | 宝塔 → 数据库 → 添加：库名 `lilishop`（utf8mb4），账号密码记下来 |
| 4 | 4 个站点 + SSL | 宝塔 → 网站：`api.` / `admin.` / `store.` / `www.` + 你的域名，各配好证书 |
| 5 | 时区 | `timedatectl set-timezone Asia/Shanghai` |
| 6 | 服务器规格 | ≥ 2核4G（3 个 jar 各 512m + MySQL + Docker Redis） |

无需在安全组/防火墙放行任何新端口（8885/8887/8888/16379 全部只监听 127.0.0.1）。

## 三、本地执行（Windows Git Bash）

```bash
# 1) 首次：配置 SSH 免密
ssh-copy-id -p 22 root@你的服务器IP

# 2) 编辑配置（必填：IP、4 个域名、MySQL 密码、Docker Redis 密码）
notepad E:/BUILD_SOFT_PROJECT/plilishop/deploy/deploy.conf

# 3) 一键部署
cd /e/BUILD_SOFT_PROJECT/plilishop/deploy
./build-deploy.sh            # 全量（后端+前端+数据库初始化）
./build-deploy.sh --backend  # 以后只改了 Java 代码
./build-deploy.sh --frontend # 以后只改了前端代码
```

脚本会自动：Maven 打包 3 个 jar → 构建三端 dist 并改写 API 地址 →
渲染生产配置（数据库/Redis/Docker）→ 打 tar 上传 → 触发服务器安装
（Docker Redis → 建库导表（首次）→ systemd 部署 → dist 发布 → 健康检查）。

## 四、服务器上的手动收尾（仅首次，脚本结束时会提示）

1. **配置 API 反代**：宝塔 → 网站 → `api.你的域名` → 设置 → 配置文件，
   把部署包里的 `nginx-api.conf` 整段粘贴进 `server{...}`（443 块）内，保存重载。
2. 三个静态站点确认默认文档为 `index.html`。
3. 验收：
   - `https://admin.你的域名` → admin / 123456（平台后台）
   - `https://www.你的域名` → PC 商城可浏览、登录、滑块验证码可拖
   - `https://store.你的域名` → 15810610731 / 123456（商家后台）
4. **立即修改默认密码**（平台后台右上角个人设置）。

## 五、日常运维命令（服务器上）

```bash
systemctl status   lilishop-manager-api lilishop-buyer-api lilishop-im-api  # 状态
systemctl restart  lilishop-manager-api                                    # 重启某个服务
journalctl -u lilishop-manager-api -f                                      # 跟踪日志
tail -f /www/lilishop/logs/manager-api.log                                 # 应用日志

docker ps                          # lilishop-redis 容器状态
docker logs lilishop-redis         # Redis 日志
ls /www/lilishop/backup/           # 历次部署自动备份的旧 jar
```

数据位置：应用 `/www/lilishop/`；上传文件 `/www/lilishop/data/uploads/`；
Redis 持久化 `/www/lilishop/redis-data/`；MySQL 在宝塔默认数据目录。

## 六、常见问题（本地部署验证时踩过的坑，脚本已内置规避）

| 现象 | 原因 / 处理 |
|---|---|
| 登录滑块接口 500 | 图库表 URL 还是 127.0.0.1 —— prod-patch.sql 已自动改写为 API 域名 |
| UI 登录总提示密码错误 | 前端发 `md5(密码)`，库里须存 `bcrypt(md5)` —— prod-patch.sql 已统一重置为 123456 |
| 改密码等写操作被拦截 | `isDemoSite` 演示模式 —— 外置配置已强制 `false` |
| IM 聊天连不上 | Nginx WS 转发缺 Upgrade 头 —— nginx-api.conf 已包含（`/lili/`、`/seat/`） |
| 上传图片不显示 | OSS_SETTING 已指向 `/www/lilishop/data/uploads` + `https://api域名/files`，Nginx 直出 |
| Docker Redis 起不来 | `docker logs lilishop-redis`；端口 16379 被占则改 deploy.conf 的 REDIS_PORT 后重新部署 |
| 服务器重启后服务没起 | systemd 均已 enable 自启；若 Docker Redis 没起：`docker start lilishop-redis` |

## 七、文件清单

```
deploy/
├── README.md                        ← 本文档
├── deploy.conf                      ← 唯一需要编辑的配置
├── build-deploy.sh                  ← 本地一键构建+上传（Git Bash）
└── server/
    ├── setup-lilishop.sh            ← 服务器安装脚本（含 Docker Redis 部署）
    ├── application-prod.yml.template← 外置生产配置模板（DB/Redis 地址）
    ├── prod-patch.sql.template      ← 生产修正 SQL（OSS/验证码/密码）
    └── nginx-api.conf.example       ← API 站点反代片段（手动贴入宝塔）
```
