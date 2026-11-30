# PetSX 数据库全量备份

## 文件说明

| 文件 | 大小 | 表数 | 说明 |
|---|---|---|---|
| `petsx_full_20261130.sql` | ~10MB | 183 | 2026-11-30 16:47 生产环境最新全量 dump（含当日全部餐饮化/品牌化改动） |

## 包含内容

- ✅ 183 张表完整结构 + 数据
- ✅ 84+20 个餐饮商品（晟秦甄选 84 + 家家乐 20，含 SKU/相册/评价）
- ✅ 当日全部改动：晟秦甄选品牌化（logo v2/新 title）、店铺标签绑定（无空分类）、页脚直达文章、联系我们文章、钱包清零、热词清理、article 全文中恒晟秦化
- ✅ 18 个餐饮分类（6 一级 + 12 二级）
- ✅ 618 条五星好评（按品类定制评语 + 商家回复）
- ✅ 店铺餐饮化（自营店改名"PetSX甄选自营"、导航标签热销爆款/时令生鲜/肉禽蛋品/水产海鲜、演示品牌全清、帮助文章去电子演示内容）
- ✅ 烤鱼商品 AI 实拍图（kaoyu_1.jpg，图片文件需另传，见下方注意事项）
- ✅ 首页装修数据（餐饮热词/精选商品/猜你喜欢）
- ✅ PetSX 品牌配置（BASE_SETTING：Logo/备案号/公司名）
- ✅ 证照信息文章（营业执照 + ICP 许可证）
- ✅ 滑块验证码图库数据
- ✅ 账号密码（admin/15810610731/13011111111，密码统一 123456）

## 新服务器部署使用方法

### 方式一：用部署脚本（推荐）

```bash
# 1. 修改 deploy.conf 中的服务器信息
# 2. 把本文件放到 deploy/sql-dump/ 下（已有）
# 3. 执行一键部署
./build-deploy.sh
# 脚本会自动检测库为空时导入此 dump（需重命名为 lilishop.sql 放 deploy/sql/ 下）
```

### 方式二：手动导入

```bash
# 1. 建库
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS lilishop DEFAULT CHARACTER SET utf8mb4;"

# 2. 导入
mysql -u root -p --default-character-set=utf8mb4 lilishop < petsx_full_20261130.sql

# 3. 创建数据库账号（如需要）
mysql -u root -p -e "CREATE USER 'lilishop'@'127.0.0.1' IDENTIFIED BY '你的密码';
GRANT ALL PRIVILEGES ON lilishop.* TO 'lilishop'@'127.0.0.1';
FLUSH PRIVILEGES;"

# 4. 验证
mysql -u lilishop -p lilishop -e "SELECT COUNT(*) FROM li_goods WHERE delete_flag=0;"
# 应返回 84
```

## 注意事项

1. **图片不在 SQL 里**：商品图片/Logo/证照图在服务器 `/www/lilishop/data/uploads/` 目录，需单独迁移或用 `deploy/goods_real/` + `deploy/goods_real2/` + `deploy/branding/` 中的文件
2. **装修数据中的图片 URL** 指向 `https://api.petsx.uk`，新部署时需批量替换为新域名（部署脚本会自动处理）
3. **密码格式**：所有账号密码存储为 `bcrypt(md5('123456'))`，前端登录时发送 md5 后的密码
4. **评价状态**：`li_member_evaluation.status` 必须为 `OPEN` 才会在前端显示
