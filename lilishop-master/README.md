# Multi-Shop-Platform

基于 [lilishop 4.3](https://github.com/lilishop/lilishop) 商城系统的多商户平台二次开发工作区。

> 单体部署 + 逻辑多租户（store_id）的 B2B2C 商城：平台端 `/manager`、商家端 `/store`、买家端 `/buyer`、IM 客服四端，共享 `framework` 模块与同一 MySQL。

## 目录结构

```
├── lilishop-master/     # 后端源码（Spring Boot 4 / JDK 21，三应用：manager-api / buyer-api / im-api）
│   └── manager-api/data/uploads/verification/   # 滑块验证码图库（部署脚本依赖）
├── analysis/            # 全量代码分析报告（带 文件:行号 引用）
│   ├── 00-项目整体理解与二开切入.md   # 总览：架构/入驻链路/二开路线 M0-M4
│   ├── db-schema.md                  # 178 张表数据模型
│   ├── auth-multitenancy.md          # 认证鉴权与越权清单
│   ├── trade-store-isolation.md      # 商品-订单-售后的店铺隔离
│   └── finance-settlement.md         # 账单/佣金/结算闭环
```

## 本地快速启动

依赖：JDK 21、MySQL 8、Redis、Maven。

1. 建库 `lilishop`（utf8mb4），导入官方全量 SQL 及 patches（见 `DB/README.md`）
2. 修改三端 `src/main/resources/application.yml` 的 MySQL/Redis 地址
3. 构建：`mvn -DskipTests clean install`
4. 启动：三个模块各自 `java -jar target/*-4.3.jar`
   - manager-api :8887（平台端 + 商家端 API）
   - buyer-api :8888（买家端 API）
   - im-api :8885（IM/WebSocket）

## 说明

- 前端（lilishop-ui）与生产部署套件不在本仓库，另行管理
- 滑块验证码依赖 `li_verification_source` 表数据与 `verification/` 图库文件，两者缺一不可
- 会员/商家登录密码存储格式为 `bcrypt(md5(密码))`（前端登录先 md5 再提交）
