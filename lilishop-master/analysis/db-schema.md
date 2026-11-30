# lilishop 4.3 数据库结构分析（实体反推）

> 数据来源：`framework/src/main/java/cn/lili/modules/**/entity/dos/*.java` 的 `@TableName` / `@TableField` 注解 + 字段声明；
> 仓库内无基础 DDL（`DB/README.md` 指向 gitee docker 仓库），因此本文档中的表结构 = 实体反推结果，不是 MySQL 实际结构。
> 增量脚本单独在第 6 节对照。生成时间基线：源码 master 分支快照（含 2026-08 的订单发货改造）。

## 1. 统计口径

| 项 | 值 |
| --- | --- |
| 扫描的实体文件 | 182 个（`*/entity/dos/*.java`） |
| 有 `@TableName` 的实体 | 178 个 |
| 无 `@TableName` 的类 | 4 个（见第 7 节，均非数据库表） |
| 推断表总数 | **178** 张 |
| 覆盖业务模块 | 21 个目录有表 |
| 含 `store_id` 字段的表 | **60** 张 |
| 字段全部无时间类型的表 | 11 张 |
| 用 `@TableField` 改写物理列名的字段 | 20 个 |

### 1.1 父类字段（继承自 `cn.lili.mybatis`）

| 父类 | 字段 | 说明 |
| --- | --- | --- |
| `BaseEntity` | `id`(PK)、`createBy`、`createTime`⏱、`updateBy`、`updateTime`⏱、`deleteFlag` | 全量审计字段；`deleteFlag` 由 MyBatis-Plus 逻辑删除接管（`bit(1)`） |
| `BaseIdEntity` | `id`(PK) | 仅主键，用于统计/关联表（如 `li_clerk_role`、`li_user_role`、`li_s_platform_view_data`） |
| `BaseTenantEntity` | `BaseEntity` 全部 + `tenantId` | 多租户扩展位；本次扫描**没有任何实体继承它**（`tenant_id` 列目前是死设计） |

约定：下文表格里 `**粗体**` = 主键，`⏱` = 时间字段，`a→b` = `@TableField("b")` 映射到物理列 `b`（MyBatis-Plus 驼峰转下划线的例外）。

## 2. 模块分布

| 模块目录 | 中文 | 表数 |
| --- | --- | --- |
| `member` | 会员/店铺员工 | 29 |
| `goods` | 商品 | 21 |
| `promotion` | 营销 | 21 |
| `distribution` | 分销 | 15 |
| `order` | 订单/售后 | 14 |
| `appointment` | 预约服务 | 9 |
| `procurement` | 采购/库存 | 9 |
| `permission` | 平台权限 | 8 |
| `store` | 店铺 | 7 |
| `live` | 直播 | 6 |
| `system` | 系统 | 6 |
| `im` | 客服/IM | 5 |
| `message` | 消息 | 5 |
| `page` | 页面/内容 | 5 |
| `wallet` | 钱包 | 4 |
| `wxchannels` | 视频号 | 4 |
| `sms` | 短信 | 3 |
| `search` | 搜索 | 2 |
| `statistics` | 统计 | 2 |
| `wechat` | 微信 | 2 |
| `verification` | 核销 | 1 |
| **合计** | | **178** |

## 3. 多商户隔离：`store_id` 表清单

60 张表带 `store_id`（`storeId` 字段或 `@TableField("store_id")`）。语义三种：

- **数据归属**：行属于某店，查询必须带 `store_id` 条件（goods/order/promotion 等主体）。
- **平台行**：`store_id = 0`（营销域约定，见 `BasePromotions.storeId` 注释「如果是平台，这个值为 0」）或 `-1`（`li_s_platform_view_data` 默认 `-1`）。
- **隔离键兼路由键**：`li_clerk` / `li_store_role` 等既是归属也是权限判定入口。

| 模块 | 表 | 类 |
| --- | --- | --- |
| appointment | `li_appointment_goods_ext` | AppointmentGoodsExt |
| appointment | `li_appointment_order_ext` | AppointmentOrderExt |
| appointment | `li_appointment_service_staff` | AppointmentServiceStaff |
| appointment | `li_appointment_slot_stock` | AppointmentSlotStock |
| appointment | `li_appointment_slot_template` | AppointmentSlotTemplate |
| appointment | `li_appointment_store_config` | AppointmentStoreConfig |
| appointment | `li_appointment_system_form` | AppointmentSystemForm |
| appointment | `li_appointment_verification_code` | AppointmentVerificationCode |
| appointment | `li_appointment_work_order` | AppointmentWorkOrder |
| distribution | `li_distribution_goods` | DistributionGoods |
| distribution | `li_distribution_order` | DistributionOrder |
| goods | `li_card_key` | CardKey |
| goods | `li_commodity` | Commodity |
| goods | `li_goods` | Goods |
| goods | `li_goods_sku` | GoodsSku |
| goods | `li_specification` | Specification |
| goods | `li_store_goods_label` | StoreGoodsLabel |
| goods | `li_studio` | Studio |
| live | `li_live_block` | LiveBlock |
| live | `li_live_goods` | LiveGoods |
| live | `li_live_room` | LiveRoom |
| member | `li_clerk` | Clerk |
| member | `li_foot_print` | FootPrint |
| member | `li_member` | Member |
| member | `li_member_evaluation` | MemberEvaluation |
| member | `li_store_collection` | StoreCollection |
| member | `li_store_department` | StoreDepartment |
| member | `li_store_menu_role` | StoreMenuRole |
| member | `li_store_role` | StoreRole |
| message | `li_store_message` | StoreMessage |
| order | `li_after_sale` | AfterSale |
| order | `li_order` | Order |
| order | `li_order_complaint` | OrderComplaint |
| order | `li_receipt` | Receipt |
| order | `li_store_flow` | StoreFlow |
| permission | `li_system_log` | SystemLog |
| procurement | `li_damage_report` | DamageReport |
| procurement | `li_inventory_count` | InventoryCount |
| procurement | `li_procurement_inbound` | ProcurementInbound |
| procurement | `li_procurement_order` | ProcurementOrder |
| promotion | `li_coupon` | Coupon |
| promotion | `li_coupon_activity` | CouponActivity |
| promotion | `li_flash_discount` | FlashDiscount |
| promotion | `li_full_discount` | FullDiscount |
| promotion | `li_kanjia_activity_goods` | KanjiaActivityGoods |
| promotion | `li_member_coupon` | MemberCoupon |
| promotion | `li_nth_item_discount` | NthItemDiscount |
| promotion | `li_pintuan` | Pintuan |
| promotion | `li_points_goods` | PointsGoods |
| promotion | `li_promotion_goods` | PromotionGoods |
| promotion | `li_seckill` | Seckill |
| promotion | `li_seckill_apply` | SeckillApply |
| statistics | `li_s_platform_view_data` | PlatformViewData |
| store | `li_bill` | Bill |
| store | `li_freight_template` | FreightTemplate |
| store | `li_store_address` | StoreAddress |
| store | `li_store_detail` | StoreDetail |
| store | `li_store_logistics` | StoreLogistics |
| system | `li_service_notice` | ServiceNotice |
| wxchannels | `li_wx_channel_goods` | WxChannelGoods |

注：`li_seckill` 用的是复数键 `storeIds`（参与店铺集合），不是 `store_id`，未计入上表；`Distribution`/`DistributionCustomerRelation` 等分销主体表**不带** `store_id`（分销是平台级）。

## 4. 店铺维度账号权限表族

店铺侧 RBAC 是**平台侧 RBAC 的完整平行副本**，两套表族结构一一对应，只是多了一个 `store_id` 维度。平台侧：`li_admin_user` / `li_role` / `li_menu` / `li_role_menu` / `li_user_role` / `li_department` / `li_department_role`；店铺侧：`li_clerk` / `li_store_role` / `li_store_menu` / `li_store_menu_role` / `li_clerk_role` / `li_store_department` / `li_store_department_role`。

### 4.1 表族清单

| 表 | 实体类 | 职责 | 关键字段 | store_id |
| --- | --- | --- | --- | --- |
| `li_clerk` | `Clerk` | 店铺员工（店员账号的身份扩展） | `memberId`、`departmentId`、`roleIds`(逗号串冗余)、`shopkeeper`(店长)、`isSuper`、`status` | 有 |
| `li_clerk_role` | `StoreClerkRole` | 店员 ↔ 角色 多对多 | `clerkId`、`roleId`（继承 `BaseIdEntity`，无审计列） | 无 |
| `li_store_role` | `StoreRole` | 店铺角色字典 | `name`、`defaultRole`(新店员默认角色)、`description` | 有 |
| `li_store_menu` | `StoreMenu` | 商家后台菜单树（`parentId` 自关联，`level` 层级，`permission` 权限串） | `title`、`name`、`path`、`frontRoute`、`sortOrder` | **无** |
| `li_store_menu_role` | `StoreMenuRole` | 角色 ↔ 菜单 多对多 | `roleId`、`menuId`、`isSuper` | 有（仅写入，见 4.4） |
| `li_store_department` | `StoreDepartment` | 店铺部门树 | `title`、`parentId`、`sortOrder` | 有 |
| `li_store_department_role` | `StoreDepartmentRole` | 部门 ↔ 角色 多对多 | `roleId`、`departmentId` | **无** |

### 4.2 关联链路（谁指向谁）

```
li_member.id
  └─member_id─> li_clerk.id ──clerk_id──> li_clerk_role.clerk_id
                    │                          └─role_id─> li_store_role.id
                    │                                          ▲
                    └─department_id─> li_store_department.id    │
                                           │                    │
                        li_store_department_role.department_id  │
                        li_store_department_role.role_id ───────┘

li_store_role.id <──role_id── li_store_menu_role ──menu_id──> li_store_menu.id
                                                              └─parent_id─> li_store_menu.id（树）
```

- `li_clerk.member_id → li_member.id`：店员身份挂在会员账号上，商家后台登录主体仍是 `li_member`（`haveStore = true` + `storeId`，`MemberServiceImpl.checkMemberStore()` 还校验 `li_store.store_disable = 'OPEN'`）。
- `li_clerk_role.clerk_id → li_clerk.id`，`li_clerk_role.role_id → li_store_role.id`。
- `li_store_department_role.department_id → li_store_department.id`，`.role_id → li_store_role.id`。
- `li_store_menu_role.role_id → li_store_role.id`，`.menu_id → li_store_menu.id`。
- `li_clerk.department_id → li_store_department.id`；`li_clerk.roleIds` 是 `li_clerk_role` 的逗号串冗余副本。

### 4.3 运行时鉴权 SQL（源码原文，`StoreMenuMapper`）

按用户取菜单（`StoreMenuMapper.java:26-31`）：

```sql
SELECT menu.* FROM li_store_menu AS menu WHERE menu.id IN (
  SELECT rm.menu_id FROM li_store_menu_role AS rm WHERE rm.role_id IN (
    SELECT ur.role_id FROM li_clerk_role AS ur WHERE ur.clerk_id = #{userId})
  OR rm.role_id IN (
    SELECT dr.role_id FROM li_store_department_role AS dr WHERE dr.department_id = (
      SELECT department_id FROM li_clerk AS au WHERE au.id = #{userId})))
```

取菜单树 + 超管标记（`StoreMenuMapper.java:39-42`）：

```sql
SELECT rm.is_super AS is_super, m.* FROM li_store_menu AS m
INNER JOIN li_store_menu_role AS rm ON rm.menu_id = m.id
WHERE rm.role_id IN (SELECT ur.role_id FROM li_clerk_role AS ur WHERE ur.clerk_id = #{userId})
   OR rm.role_id IN (SELECT dr.role_id FROM li_store_department_role AS dr
                     INNER JOIN li_clerk AS au ON au.department_id = dr.department_id
                     WHERE au.id = #{userId})
GROUP BY m.id, rm.is_super ORDER BY rm.is_super DESC
```

店员列表（`ClerkMapper.java:30`）：`select li_clerk.*, m.id, m.mobile as mobile from li_clerk inner join li_member as m on li_clerk.member_id = m.id`。

### 4.4 结论

1. **授权是两条通道取并集**：直接角色（`li_clerk_role`）∪ 部门角色（`li_store_department_role`），SQL 里就是 `OR`。想收权限必须两处都摘，只删 `li_clerk_role` 不会生效。
2. **菜单树是平台全局的**：`li_store_menu` 没有 `store_id`，店铺不能自定义菜单，只能通过 `li_store_menu_role` 给自家角色勾选可见项。所以「店铺菜单定制」在数据层不存在。
3. **`li_store_menu_role.store_id` 是冗余审计列**：写入时从 `UserContext` 取当前店铺（`StoreMenuRoleServiceImpl.updateRoleMenu()`），但所有查询只按 `role_id`/`menu_id` join，从不用它过滤。别指望它做隔离。
4. **`li_store_department_role` 没有 `store_id`，是隔离的结构性弱点**：`updateByDepartmentId()` 直接 `remove(department_id) + saveBatch(list)`，不在表内校验 `role_id` 是否属于本店；隔离完全依赖上层传参。跨店写入 `role_id` 就会让别店部门继承本店角色。
5. **`isSuper` 有两种语义**：`li_clerk.isSuper = true` 时 `ClerkServiceImpl` 会把 `roleIds` 清空（`:179-184`）并跳过角色绑定，走全量菜单；`li_store_menu_role.isSuper` 则是「该角色对该菜单是否超管可见」的标记，`getUserRoleMenu` 用它排序并透出。
6. **`li_clerk.roleIds` 与 `li_clerk_role` 双写**：`ClerkServiceImpl:184` 写逗号串，`:188/:251-253` 又写关联表。任何绕过 service 的直改 SQL 都会让两处漂移，且菜单 SQL 只认关联表。
7. **关联表是权威，删除有前置校验**：`StoreRoleServiceImpl.deleteRoles()`（`:71-80`）先查 `li_store_department_role`、`li_clerk_role` 是否有引用，有则抛 `PERMISSION_DEPARTMENT_ROLE_ERROR` / `PERMISSION_USER_ROLE_ERROR`，然后才 `removeByIds` 并清理 `li_store_menu_role`。
8. **店铺维度的强制约束在服务层**：`li_store_role`、`li_store_department`、`li_clerk` 的所有增删改都拿 `UserContext.getCurrentUser().getStoreId()` 比对（`StoreRoleServiceImpl:67,97,108,115`；`ClerkServiceImpl:65,77,176`；`StoreDepartmentServiceImpl:49,116`），库里没有外键，越权由代码兜。
9. **店长不可删改**：`shopkeeper = true` 的店员在编辑/删除入口直接抛 `CANT_EDIT_CLERK_SHOPKEEPER`（`ClerkServiceImpl:171-172,280,310`）。


## 5. 分模块表结构

字段按「父类在前、自身在后」顺序列出。

### 5.1 `member`（会员/店铺员工，29 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_clerk` | Clerk | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、clerkName、memberId、storeId、departmentId、roleIds、shopkeeper、isSuper、status |
| `li_clerk_role` | StoreClerkRole | 3 | **id**、clerkId、roleId |
| `li_foot_print` | FootPrint | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、storeId、goodsId、skuId |
| `li_goods_collection` | GoodsCollection | 4 | **id**、⏱createTime、memberId、skuId |
| `li_member` | Member | 24 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、username、password、nickName、sex、⏱birthday、regionId、region、mobile、point、totalPoint、face、disabled、haveStore、storeId、clientEnum、⏱lastLoginDate、gradeId、experience |
| `li_member_address` | MemberAddress | 16 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、name、mobile、consigneeAddressPath、consigneeAddressIdPath、detail、isDefault、alias、lon、lat |
| `li_member_benefit` | MemberBenefit | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、benefitName、benefitLogo、benefitType、benefitDesc、benefitSort、benefitState、benefitConfig |
| `li_member_evaluation` | MemberEvaluation | 29 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、storeId、storeName、goodsId、skuId、memberName、memberProfile、goodsName、goodsImage、orderNo、grade、content、images、status、reply、replyImage、haveImage、haveReplyImage、replyStatus、top、deliveryScore、serviceScore、descriptionScore |
| `li_member_experience_log` | MemberExperienceLog | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、memberName、ruleKey、bizId、experience、beforeExperience、variableExperience、content |
| `li_member_grade` | MemberGrade | 15 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、gradeName、isDefault、gradeImage、gradeBackground、gradeFontColor、requiredExperience、gradeSort、gradeState、benefitIds |
| `li_member_grade_benefit_grant` | MemberGradeBenefitGrant | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、gradeId |
| `li_member_group` | MemberGroup | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、groupName、description |
| `li_member_group_user` | MemberGroupUser | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、groupId、memberId |
| `li_member_notice` | MemberNotice | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、isRead、receiveTime、title、content |
| `li_member_notice_log` | MemberNoticeLog | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、content、memberIds、adminId、adminName、⏱sendTime、sendType |
| `li_member_notice_senter` | MemberNoticeSenter | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、content、memberIds、sendType |
| `li_member_points_history` | MemberPointsHistory | 11 | **id**、createBy、⏱createTime、memberId、memberName、point、beforePoint、variablePoint、content、pointType、pointSource |
| `li_member_receipt` | MemberReceipt | 10 | **id**、receiptTitle、taxpayerId、receiptContent、memberId、memberName、receiptType、isDefault、deleteFlag、⏱createTime |
| `li_member_share_buy_log` | MemberShareBuyLog | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、inviterId、inviteeId、orderSn、orderAmount、rewardExperience、rewardStatus |
| `li_member_share_code` | MemberShareCode | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、shareCode、state |
| `li_member_share_log` | MemberShareLog | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、shareScene、sharePage、relatedId |
| `li_member_share_register_log` | MemberShareRegisterLog | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、inviterId、inviteeId、inviteeMobile、shareCode、rewardExperience、rewardStatus |
| `li_member_sign` | MemberSign | 6 | **id**、⏱createTime、memberName、memberId、signDay、day |
| `li_store_collection` | StoreCollection | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、storeId |
| `li_store_department` | StoreDepartment | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、title、parentId、sortOrder |
| `li_store_department_role` | StoreDepartmentRole | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、roleId、departmentId |
| `li_store_menu` | StoreMenu | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、name、path、level、frontRoute、parentId、sortOrder、permission |
| `li_store_menu_role` | StoreMenuRole | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、roleId、menuId、storeId、isSuper |
| `li_store_role` | StoreRole | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、storeId、defaultRole、description |

### 5.2 `goods`（商品，21 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_brand` | Brand | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、logo |
| `li_card_key` | CardKey | 16 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、skuId、goodsId、storeId、cardNo、cardSecret、status、orderSn、orderItemSn、memberId、⏱allocatedTime |
| `li_category` | Category | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、parentId、level、sortOrder、commissionRate、image、supportChannel |
| `li_category_brand` | CategoryBrand | 5 | **id**、createBy、⏱createTime、categoryId→category_id、brandId→brand_id |
| `li_category_parameter` | CategoryParameter | 5 | **id**、createBy、⏱createTime、categoryId→category_id、parameterId→parameter_id |
| `li_category_specification` | CategorySpecification | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、categoryId、specificationId |
| `li_commodity` | Commodity | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsImage、name、priceType、price、price2、url、liveGoodsId、auditId、auditStatus、storeId、goodsId、skuId |
| `li_goods` | Goods | 39 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsName、price、brandId、categoryPath、goodsUnit、sellingPoint、marketEnable、intro、buyCount、quantity、grade、thumbnail、small、original、storeCategoryPath、commentNum、storeId、storeName、templateId、authFlag、authMessage、underMessage、⏱scheduledUpperTime、scheduledUpperReason、⏱scheduledDownTime、scheduledDownReason、selfOperated、mobileIntro、goodsVideo、recommend、salesModel、goodsType、params |
| `li_goods_gallery` | GoodsGallery | 8 | **id**、createBy、goodsId、thumbnail、small、original、isDefault、sort |
| `li_goods_group` | GoodsGroup | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、groupName、description |
| `li_goods_group_goods` | GoodsGroupGoods | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、groupId、goodsId |
| `li_goods_search_param` | GoodsSearchParam | 5 | **id**、goodsId、paramName、paramValue、paramSort |
| `li_goods_sku` | GoodsSku | 47 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsId、specs、simpleSpecs、freightTemplateId、promotionFlag、promotionPrice、goodsName、sn、brandId、categoryPath、goodsUnit、sellingPoint、weight、marketEnable、intro、price、cost、viewCount、buyCount、virtualSales、quantity、grade、thumbnail、big、small、original、storeCategoryPath、commentNum、storeId、storeName、templateId、authFlag、authMessage、underMessage、selfOperated、mobileIntro、goodsVideo、recommend、salesModel、goodsType、alertQuantity |
| `li_goods_unit` | GoodsUnit | 7 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name |
| `li_goods_words` | GoodsWords | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、words、wholeSpell、abbreviate、type、sort |
| `li_parameters` | Parameters | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、paramName、options、isIndex、required、sort |
| `li_specification` | Specification | 4 | **id**、specName、storeId、specValue |
| `li_store_goods_label` | StoreGoodsLabel | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、labelName、sortOrder、parentId、level |
| `li_studio` | Studio | 22 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、coverImg、startTime、endTime、anchorName、anchorWechat、shareImg、feedsImg、mediaUrl、roomId、qrCodeUrl、storeId、roomGoodsNum、roomGoodsList、recommend、status |
| `li_studio_commodity` | StudioCommodity | 3 | **id**、roomId、goodsId |
| `li_wholesale` | Wholesale | 6 | **id**、goodsId、skuId、templateId、num、price |

### 5.3 `promotion`（营销，21 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_coupon` | Coupon | 27 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、couponName、couponType、price、couponDiscount、getType、storeCommission、description、publishNum、couponLimitNum、usedNum、receivedNum、consumeThreshold、rangeDayType、effectiveDays |
| `li_coupon_activity` | CouponActivity | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、couponActivityType、activityScope、couponFrequencyEnum、activityScopeInfo |
| `li_coupon_activity_item` | CouponActivityItem | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、activityId、couponId、num |
| `li_flash_discount` | FlashDiscount | 15 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、limitNum、description |
| `li_full_discount` | FullDiscount | 27 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、fullMoney、fullMinusFlag、fullMinus、fullRateFlag、fullRate、pointFlag、point、freeFreightFlag、giftFlag、giftId、couponFlag、couponId、title、description |
| `li_gift_card_cash_activity` | GiftCardCashActivity | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、giftCardName、cardType、faceValue、validityType、⏱validEndTime、validMonthsAfterActivate、stockTotal |
| `li_gift_card_cash_create_batch` | GiftCardCashCreateBatch | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、activityId、quantity、batchRemark→batch_name、createUserName→create_user_name、createUserMobile→create_user_mobile |
| `li_gift_card_cash_credential` | GiftCardCashCredential | 19 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、activityId、createBatchId、issueBatchId、cardNo、cardSecret、faceValue、memberId、⏱bindTime、activateMemberId、⏱activateTime、⏱expireTime、balance、status |
| `li_gift_card_cash_issue_batch` | GiftCardCashIssueBatch | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、activityId、issueUserName、issueUserMobile、totalCards、totalRows |
| `li_kanjia_activity` | KanjiaActivity | 15 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、kanjiaActivityGoodsId、memberId、memberName、surplusPrice、purchasePrice、skuId、goodsName、thumbnail、status |
| `li_kanjia_activity_goods` | KanjiaActivityGoods | 23 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、settlementPrice、originalPrice、purchasePrice、goodsId、skuId、goodsName、thumbnail、stock、lowestPrice、highestPrice |
| `li_kanjia_activity_log` | KanjiaActivityLog | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、kanjiaActivityId、kanjiaMemberId、kanjiaMemberName、kanjiaMemberFace、kanjiaPrice、surplusPrice |
| `li_member_coupon` | MemberCoupon | 26 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、couponId、storeId、storeName、price、discount、consumeThreshold、memberName、memberId、scopeType、couponType、scopeId、⏱startTime、⏱endTime、getType、platformFlag、storeCommission、⏱consumptionTime、memberCouponStatus、liveRoomId、liveRoomName |
| `li_member_coupon_sign` | MemberCouponSign | 5 | **id**、couponActivityId、memberId、⏱invalidTime、⏱createTime |
| `li_nth_item_discount` | NthItemDiscount | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、nthNum、discountType、discountValue、description |
| `li_pintuan` | Pintuan | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、requiredNum、limitNum、fictitious、pintuanRule |
| `li_points_goods` | PointsGoods | 23 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、goodsId、skuId、goodsName、originalPrice、settlementPrice、pointsGoodsCategoryId、pointsGoodsCategoryName、thumbnail、activeStock、points |
| `li_points_goods_category` | PointsGoodsCategory | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、parentId、level、sortOrder |
| `li_promotion_goods` | PromotionGoods | 27 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、storeName、goodsId、skuId、goodsName、thumbnail、⏱startTime、⏱endTime、promotionId、promotionType、goodsType、title、num、originalPrice、price、points、limitNum、quantity、categoryPath、scopeType、scopeId |
| `li_seckill` | Seckill | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeName、storeId、promotionName、⏱startTime、⏱endTime、scopeType、scopeId、⏱applyEndTime、seckillRule、hours、storeIds、goodsNum |
| `li_seckill_apply` | SeckillApply | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、seckillId、timeLine、skuId、goodsName、storeId、storeName、price、quantity、promotionApplyStatus、failReason、salesNum、originalPrice |

### 5.4 `distribution`（分销，15 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_distribution` | Distribution | 24 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、memberName、rebateTotal、canRebate、commissionFrozen、distributionOrderCount、distributionStatus、distributionOrderPrice、gradeId、parentDistributionId、inviteCode、⏱joinTime、validSalesAmount、validCommissionAmount、validCustomerCount、inviteCount、withdrawalFrozen、withdrawnTotal |
| `li_distribution_bank_card` | DistributionBankCard | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、distributionId、holderName、bankName、cardNo、isDefault |
| `li_distribution_cash` | DistributionCash | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sn、distributionId、distributionName、price、⏱payTime、distributionCashStatus、name、idNumber、settlementBankAccountName、settlementBankAccountNum、settlementBankBranchName |
| `li_distribution_customer_relation` | DistributionCustomerRelation | 20 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、distributionId、bindSource、inviteCode、bindMode、permanentBindMode、relationStatus、⏱bindTime、⏱lastScanTime、⏱expireAt、⏱permanentAt、⏱pendingPermanentDeadline、triggerOrderSn、starred |
| `li_distribution_customer_relation_log` | DistributionCustomerRelationLog | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、relationId、memberId、changeType、beforeDistributionId、afterDistributionId、beforeRelationStatus、afterRelationStatus、⏱beforeExpireAt、⏱afterExpireAt、reason、operatorId、operatorType |
| `li_distribution_goods` | DistributionGoods | 14 | **id**、createBy、⏱createTime、goodsId、goodsName、skuId、specs、storeId、storeName、commission、price、thumbnail、authStatus→auth_status、authRemark→auth_remark |
| `li_distribution_grade` | DistributionGrade | 16 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、gradeName、sortOrder→grade_sort、salesThreshold、commissionThreshold、inviteThreshold、enableSalesCondition→sales_enabled、enableCommissionCondition→commission_enabled、enableInviteCondition→invite_enabled、goodsCommissionRate→product_commission_rate、inviteCommissionRate |
| `li_distribution_grade_history` | DistributionGradeHistory | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、distributionId、gradeId、previousGradeId、gradeName、goodsCommissionRate、inviteCommissionRate、⏱upgradeTime |
| `li_distribution_import_batch` | DistributionImportBatch | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、fileName、totalCount、successCount、failCount、status、operatorId、operatorName、remark |
| `li_distribution_import_item` | DistributionImportItem | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、batchId、rowNum、mobile、openId、nickname、inviterMobile、inviterOpenId、gradeSort、distributionId、status、failReason |
| `li_distribution_order` | DistributionOrder | 30 | **id**、⏱createTime、distributionOrderStatus、memberId、memberName、distributionId、distributionName、inviteDistributionId、inviteDistributionName、performanceDistributorId、selfPurchase、⏱paymentTime、commissionPool、⏱settleCycle、⏱settleTime、directCommission→rebate、inviteCommission、sellBackRebate、inviteSellBackRebate、storeId、storeName、orderSn、orderItemSn、goodsId、goodsName、skuId、specs、image、num、refundNum |
| `li_distribution_recruit_application` | DistributionRecruitApplication | 23 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、planId、planVersion→plan_version_no、applySource→apply_source、auditMode→audit_mode_snapshot、applicationStatus、recruitToken、recruitInviterId、boundDistributorId、agreementContent、⏱agreementAcceptTime、conditionSnapshot、applyFormSnapshot→apply_form_snapshot、auditUserId、⏱auditTime、rejectReason、distributionId |
| `li_distribution_share_event` | DistributionShareEvent | 15 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、eventId、shareId、distributionId、goodsId、skuId、channel、triggerPage、shareButtonType、⏱shareTime |
| `li_distribution_visit_event` | DistributionVisitEvent | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、eventId、shareId、distributionId、goodsId、visitorId、memberId、⏱visitTime |
| `li_distribution_wallet_log` | DistributionWalletLog | 21 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、distributionId、bizType、bizSn、changeAmount、beforeCanRebate、afterCanRebate、beforeCommissionFrozen、afterCommissionFrozen、beforeWithdrawalFrozen、afterWithdrawalFrozen、beforeWithdrawnTotal、afterWithdrawnTotal、operatorId、remark、idempotentKey |

### 5.5 `order`（订单/售后，14 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_after_sale` | AfterSale | 41 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sn、orderSn、orderItemSn、tradeSn、memberId、memberName、storeId、storeName、goodsId、skuId、num、goodsImage、goodsName、specs、flowPrice、reason、problemDesc、afterSaleImage、serviceType、serviceStatus、refundWay、accountType、bankAccountNumber、bankAccountName、bankDepositName、auditRemark、payOrderNo、applyRefundPrice、actualRefundPrice、refundPoint、⏱refundTime、mLogisticsNo、mLogisticsCode、mLogisticsName、⏱mDeliverTime |
| `li_after_sale_log` | AfterSaleLog | 8 | **id**、createBy、⏱createTime、sn、operatorId、operatorType、operatorName、message |
| `li_after_sale_reason` | AfterSaleReason | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、reason、serviceType |
| `li_order` | Order | 58 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sn、tradeSn、storeId、storeName、memberId、memberName、orderStatus、payStatus、deliverStatus、receivableNo、paymentMethod、deductionMethod、⏱paymentTime、consigneeName、consigneeMobile、deliveryMethod、consigneeAddressPath、consigneeAddressIdPath、consigneeDetail、flowPrice、goodsPrice、freightPrice、discountPrice、updatePrice、logisticsNo、logisticsCode、logisticsName、weight、goodsNum、remark、sellerRemark、cancelReason、⏱completeTime、⏱logisticsTime、payOrderNo、clientType、needReceipt、parentOrderSn、promotionId、orderType、orderPromotionType、priceDetail、canReturn、verificationCode、distributionId、useStoreMemberCouponIds、usePlatformMemberCouponId、qrCode、storeAddressPath、storeAddressMobile、storeAddressCenter、liveRoomId |
| `li_order_complaint` | OrderComplaint | 32 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、complainTopic、content、images、complainStatus、appealContent、⏱appealTime、appealImages、orderSn、⏱orderTime、goodsName、goodsId、skuId、goodsPrice、goodsImage、num、freightPrice、orderPrice、logisticsNo、storeId、storeName、memberId、memberName、consigneeName、consigneeAddressPath、consigneeMobile、arbitrationResult |
| `li_order_complaint_communication` | OrderComplaintCommunication | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、complainId、content、owner、ownerName、ownerId |
| `li_order_gift_card_record` | OrderGiftCardRecord | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、orderSn、tradeSn、memberId、credentialId、cardNo、deductAmount、changeAmount、balanceAfter、flowType、bizType、bizSn |
| `li_order_item` | OrderItem | 32 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、orderSn、sn、unitPrice、subTotal、goodsId、skuId、num、tradeSn、image、goodsName、categoryId、snapshotId、specs、promotionType、promotionId、goodsPrice、flowPrice、commentStatus、afterSaleStatus、priceDetail、complainStatus、complainId、returnGoodsNumber、isRefund、refundPrice、deliverNumber |
| `li_order_log` | OrderLog | 8 | **id**、createBy、⏱createTime、orderSn、operatorId、operatorType、operatorName、message |
| `li_order_package` | OrderPackage | 16 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、packageNo、orderSn、logisticsNo、logisticsCode、logisticsName、consigneeMobile、status、fulfillmentMode、deliveryRemark、⏱logisticsTime |
| `li_order_package_item` | OrderPackageItem | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、packageNo、orderSn、orderItemSn、goodsName、thumbnail、deliverNumber、⏱logisticsTime |
| `li_receipt` | Receipt | 27 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、orderSn、receiptTitle、personalName、companyName、invoiceAddress、receiptType、taxpayerId、receiptPhone、receiptEmail、companyAddress、companyPhone、bankName、bankAccount、receiptContent、receiptPrice、memberId、memberName、storeId、storeName、receiptStatus、receiptDetail |
| `li_store_flow` | StoreFlow | 38 | **id**、sn、orderSn、orderItemSn、refundSn、storeId、storeName、memberId、memberName、goodsId、goodsName、skuId、image、categoryId、specs、flowType、orderPromotionType、pointSettlementPrice、kanjiaSettlementPrice、flashDiscountSubsidy、nthItemSubsidy、siteCouponPrice、siteCouponPoint、siteCouponCommission、giftCardSubsidyPrice、distributionRebate、commissionPrice、finalPrice、settlementBasePrice、billPrice、transactionId、paymentName、num、⏱createTime、⏱billTime、fullRefund、profitSharingStatus、profitSharing |
| `li_trade` | Trade | 20 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sn、memberId、memberName、paymentMethod、payStatus、flowPrice、goodsPrice、freightPrice、discountPrice、deliveryMethod、consigneeName、consigneeMobile、consigneeAddressPath、consigneeAddressIdPath |

### 5.6 `appointment`（预约服务，9 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_appointment_goods_ext` | AppointmentGoodsExt | 26 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsId、storeId、serviceModes、showRemainingQty、bookableDateMode、⏱customDateStart、⏱customDateEnd、customWeekdays、bookingDateRangeDays、advanceBookingMode、advanceBookingHours、cancelMode、cancelHours、formSubmitMode、systemFormId、systemFormSnapshot、serviceDurationMinutes、slotDivisionMode、autoStartTime、autoEndTime |
| `li_appointment_order_ext` | AppointmentOrderExt | 24 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、orderSn、goodsId、skuId、storeId、memberId、serviceMode、slotStockId、⏱slotDate、slotStartTime、slotEndTime、quantity、contactName、contactPhone、serviceAddressSnapshot、formAnswerJson、cancelPolicySnapshot、workOrderVisibleSnapshot、refundedAmount |
| `li_appointment_service_staff` | AppointmentServiceStaff | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、clerkUserId、staffName、idPhotoUrl、contactPhone、sortOrder、status |
| `li_appointment_slot_stock` | AppointmentSlotStock | 15 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsId、skuId、storeId、⏱slotDate、slotStartTime、slotEndTime、capacity、availableQty、version |
| `li_appointment_slot_template` | AppointmentSlotTemplate | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsId、skuId、storeId、slotStartTime、slotEndTime、enabled、capacity、sortOrder |
| `li_appointment_store_config` | AppointmentStoreConfig | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、serviceMode、workOrderVisible、acceptOrderEnabled、configJson |
| `li_appointment_system_form` | AppointmentSystemForm | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、formName、formSchema、status |
| `li_appointment_verification_code` | AppointmentVerificationCode | 16 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、orderSn、orderItemSn、storeId、memberId、code、seqNo、status、⏱verifiedTime、verifiedByUserId、staffId |
| `li_appointment_work_order` | AppointmentWorkOrder | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、workOrderSn、orderSn、memberId、storeId、serviceMode、serviceStatus、⏱appointmentTime、bookerName、bookerPhone、appointmentAddress、staffId、remark |

### 5.7 `procurement`（采购/库存，9 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_damage_report` | DamageReport | 20 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sn、storeId、status、⏱damageDate、damageReasonId、remark、evidence、totalQuantity、totalAmount、makerId、makerName、⏱auditTime、auditorId、auditorName |
| `li_damage_report_item` | DamageReportItem | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、reportId、goodsId、skuId、goodsName、quantity、unitPrice、amount |
| `li_inventory_count` | InventoryCount | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sn、storeId、makerId、makerName、itemTotal、⏱countTime |
| `li_inventory_count_item` | InventoryCountItem | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、countId、goodsId、skuId、goodsName、skuName、marketEnable、quantity |
| `li_procurement_inbound` | ProcurementInbound | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、inboundSn、storeId、procurementOrderId、expectedQuantity、confirmedQuantity、pendingQuantity、totalCost、totalRetailAmount、⏱inboundTime、certificateImages、operatorId、operatorName |
| `li_procurement_inbound_item` | ProcurementInboundItem | 8 | **id**、inboundId、procurementOrderItemId、goodsId、skuId、goodsName、expectedQuantity、inboundQuantity |
| `li_procurement_order` | ProcurementOrder | 19 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、orderSn、storeId、storeName、totalAmount、totalQuantity、makerId、makerName、⏱auditTime、auditorId、auditorName、remark、stockReasonId、status |
| `li_procurement_order_item` | ProcurementOrderItem | 14 | **id**、⏱createTime、procurementOrderId、goodsId、skuId、goodsName、retailPrice、quantity、taxRate、unitPriceWithTax、unitPriceWithoutTax、subtotalWithoutTax、subtotalWithTax、receivedQuantity |
| `li_stock_reason` | StockReason | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、reason、category |

### 5.8 `permission`（平台权限，8 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_admin_user` | AdminUser | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、username、password、nickName、mobile、email、avatar、isSuper、status、description、departmentId、roleIds |
| `li_department` | Department | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、parentId、sortOrder |
| `li_department_role` | DepartmentRole | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、roleId、departmentId |
| `li_menu` | Menu | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、name、path、level、frontRoute、parentId、sortOrder、permission |
| `li_role` | Role | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、defaultRole、description |
| `li_role_menu` | RoleMenu | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、roleId、menuId、isSuper |
| `li_system_log` | SystemLog | 13 | **id**、createTime、username、requestUrl、requestParam、responseBody、ip、name、requestType、customerLog、ipInfo、costTime、storeId |
| `li_user_role` | UserRole | 3 | **id**、userId、roleId |

### 5.9 `store`（店铺，7 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_bill` | Bill | 28 | **id**、⏱createTime、sn、⏱startTime、⏱endTime、billStatus、storeId、storeName、⏱payTime、bankAccountName、bankAccountNumber、bankName、bankCode、orderPrice、refundPrice、commissionPrice、refundCommissionPrice、distributionCommission、distributionRefundCommission、siteCouponCommission、siteCouponRefundCommission、pointSettlementPrice、pointRefundSettlementPrice、kanjiaSettlementPrice、kanjiaRefundSettlementPrice、giftCardSubsidy、giftCardRefundSubsidy、billPrice |
| `li_freight_template` | FreightTemplate | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、name、pricingMethod |
| `li_freight_template_child` | FreightTemplateChild | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、freightTemplateId、firstCompany、firstPrice、continuedCompany、continuedPrice、area、areaId |
| `li_store` | Store | 28 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、memberName、storeName、⏱storeEndTime、storeDisable、selfOperated、storeLogo、storeCenter、storeDesc、storeAddressPath、storeAddressIdPath、storeAddressDetail、descriptionScore、serviceScore、deliveryScore、goodsNum、collectionNum、yzfSign、yzfMpSign、merchantEuid、pageShow、selfPickFlag |
| `li_store_address` | StoreAddress | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、addressName、center、address、mobile |
| `li_store_detail` | StoreDetail | 37 | **id**、storeId、storeName、companyName、companyAddress、companyAddressIdPath、companyAddressPath、companyPhone、companyEmail、employeeNum、registeredCapital、linkName、linkPhone、licenseNum、scope、licencePhoto、legalName、legalId、legalPhoto、settlementBankAccountName、settlementBankAccountNum、settlementBankBranchName、settlementBankJointName、goodsManagementCategory、settlementCycle、⏱settlementDay、ddCode→dd_code、salesConsigneeName、salesConsigneeMobile、salesConsigneeAddressId、salesConsigneeAddressPath、salesConsigneeDetail、salesConsignorName、salesConsignorMobile、salesConsignorAddressId、salesConsignorAddressPath、salesConsignorDetail |
| `li_store_logistics` | StoreLogistics | 17 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、logisticsId、customerName、customerPwd、monthCode、sendSite、sendStaff、faceSheetFlag、payType、expType、partnerName |

### 5.10 `live`（直播，6 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_live_block` | LiveBlock | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、userId、userName、userAvatar、liveRoomId、storeId、storeName、reason |
| `li_live_coupon` | LiveCoupon | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、couponId、couponPrice、couponName、liveRoomId、liveRoomName、hideFlag、recommend |
| `li_live_goods` | LiveGoods | 23 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsId、skuId、goodsName、stock、price、thumbnail、salesCount、storeId、storeName、originPrice、liveRoomId、sellPoint、popularity、hideFlag、canBuyFlag、soldOutFlag、recommend |
| `li_live_message` | LiveMessage | 15 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、liveRoomId、liveName、liveUserId、userId、userName、userFace、message、imGroupId、authStatus |
| `li_live_room` | LiveRoom | 29 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、description、coverImg、displayMode、viewerCount、actualViewNumber、liveIntroduce、totalLikes、totalComments、commentPeopleNumber、pushStreamServer、pushStreamCode、pullStreamUrl、⏱startTime、⏱endTime、imGroupId、orderCount、goodsCount、storeId、storeName、authFlag、liveStatus、sn |
| `li_live_user` | LiveUser | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、liveRoomId、userId、userName、userFace、watchTime、muteFlag、userSig、amount |

### 5.11 `system`（系统，6 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_app_version` | AppVersion | 10 | **id**、⏱createTime、createBy、version、versionName、content、forceUpdate、downloadUrl、type、⏱versionUpdateDate |
| `li_logistics` | Logistics | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、code、standBy、formItems、disabled |
| `li_region` | Region | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、parentId、adCode、cityCode、center、level、name、path、orderNum |
| `li_sensitive_words` | SensitiveWords | 7 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、sensitiveWord |
| `li_service_notice` | ServiceNotice | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、storeId、bannerImage、title、subTitle、toUrl、content |
| `li_setting` | Setting | 7 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、settingValue |

### 5.12 `im`（客服/IM，5 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_im_message` | ImMessage | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、fromUser、toUser、isRead、messageType、talkId、text |
| `li_im_talk` | ImTalk | 23 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、tenantId、userId1、userId2、top1、top2、disable1、disable2、name1、name2、face1、face2、storeFlag1、storeFlag2、⏱lastTalkTime、lastTalkMessage、lastMessageType、tenantName |
| `li_qa` | QA | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、tenantId、question、answer |
| `li_seat` | Seat | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、tenantId、username、face、password、nickName、disabled、mobile |
| `li_seat_setting` | SeatSetting | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、tenantId、welcome、outLineAutoReply、longTermAutoReply |

### 5.13 `message`（消息，5 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_member_message` | MemberMessage | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberId、memberName、title、content、messageId、status |
| `li_message` | Message | 10 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、content、messageRange、messageClient |
| `li_notice_message` | NoticeMessage | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、noticeNode、noticeTitle、noticeContent、noticeStatus、variable、sceneCode、emailStatus、emailContent |
| `li_short_link` | ShortLink | 7 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、originalParams |
| `li_store_message` | StoreMessage | 7 | **id**、createBy、⏱createTime、messageId、storeId、storeName、status |

### 5.14 `page`（页面/内容，5 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_article` | Article | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、title、categoryId、sort、content、openStatus、type |
| `li_article_category` | ArticleCategory | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、articleCategoryName、parentId、sort、level、type |
| `li_feedback` | Feedback | 7 | **id**、⏱createTime、userName、context、mobile、images、type |
| `li_page_data` | PageData | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、pageData、pageShow、pageType、pageClientType、num |
| `li_special` | Special | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、specialName、clientType、pageDataId |

### 5.15 `wallet`（钱包，4 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_member_wallet` | MemberWallet | 11 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、memberName、memberId、memberWallet、memberFrozenWallet、walletPassword |
| `li_member_withdraw_apply` | MemberWithdrawApply | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、applyMoney、applyStatus、memberId、memberName、inspectRemark、⏱inspectTime、sn、realName、connectNumber、errorMessage、outBillNo、wechatPackage |
| `li_recharge` | Recharge | 12 | **id**、createBy、⏱createTime、rechargeSn、memberId、memberName、rechargeMoney、rechargeWay、payStatus、paymentPluginId、receivableNo、⏱payTime |
| `li_wallet_log` | WalletLog | 8 | **id**、memberId、memberName、money、serviceType、detail、createBy、⏱createTime |

### 5.16 `wxchannels`（视频号，4 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_wx_channel_category` | WxChannelCategory | 12 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、wxCategoryId、wxCategoryName、platformCategoryId、platformCategoryName、status、materials |
| `li_wx_channel_goods` | WxChannelGoods | 18 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、goodsId、skuId、goodsName、goodsImage、categoryId、categoryName、storeId、storeName、costPrice、channelPrice、stock、status |
| `li_wx_channel_order` | WxChannelOrder | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、channelOrderSn、orderSn、memberId、memberNickName、amount、status、channelName、scene |
| `li_wx_channel_refund` | WxChannelRefund | 13 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、channelRefundSn、channelOrderSn、memberId、memberNickName、amount、status、scene |

### 5.17 `sms`（短信，3 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_sms_reach` | SmsReach | 8 | **id**、signName、smsName、messageCode、context、smsRange、num、⏱createTime |
| `li_sms_sign` | SmsSign | 8 | **id**、signName、signSource、remark、businessLicense、license、signStatus、reason |
| `li_sms_template` | SmsTemplate | 8 | **id**、templateName、templateType、remark、templateContent、templateStatus、templateCode、reason |

### 5.18 `search`（搜索，2 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_custom_words` | CustomWords | 8 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、disabled |
| `li_hot_words_history` | HotWordsHistory | 4 | **id**、keywords、score、⏱createTime |

### 5.19 `statistics`（统计，2 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_member_statistics_data` | MemberStatisticsData | 5 | **id**、⏱createDate、memberCount、newlyAdded、activeQuantity |
| `li_s_platform_view_data` | PlatformViewData | 5 | **id**、pvNum、uvNum、⏱date、storeId |

### 5.20 `wechat`（微信，2 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_wechat_message` | WechatMessage | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、code、keywords、enable、orderStatus、first、remark、sceneCode |
| `li_wechat_mp_message` | WechatMPMessage | 14 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、templateId、name、code、keywords、keywordsText、enable、orderStatus、sceneCode |

### 5.21 `verification`（核销，1 张）

| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |
| --- | --- | --- | --- |
| `li_verification_source` | VerificationSource | 9 | **id**、createBy、⏱createTime、updateBy、⏱updateTime、deleteFlag、name、resource、type |

## 6. 增量 SQL 脚本分析（`DB/升级sql/`）

`DB/升级sql/` 共 7 个脚本，全部是**增量**：没有一份是完整 DDL。按能力归类如下。

| 脚本 | 体量 | 类型 | 新增表 | 变更字段 | 能力 |
| --- | --- | --- | --- | --- | --- |
| `appointment.sql` | 21.9 KB | 建表 + 菜单 | 9 张 `li_appointment_*` | — | 到店/上门**预约服务** |
| `distribution_v2.sql` | 48.0 KB | 建表 + 改表 + 删表删列 | 12 张 | `li_distribution`、`li_distribution_order`、`li_distribution_cash`、`li_distribution_grade`、`li_distribution_goods`、`li_distribution_recruit_application` | **分销系统 v2** 重构 |
| `li_card_key.sql` | 5.1 KB | 建表 | `li_card_key` | — | **卡密/电子卡券**商品 |
| `li_goods_search_param.sql` | 2.2 KB | 建表 | `li_goods_search_param` | — | 搜索**参数倒排** |
| `li_member_coupon_live_room.sql` | 1.1 KB | 加列 | — | `li_member_coupon.live_room_id`、`live_room_name` | 直播发放优惠券来源标记 |
| `li_menu_theme_setting.sql` | 0.6 KB | 数据 | — | `li_menu` 插 1 行 | 装修**主题色**后台菜单 |
| `li_order_delivery_upgrade.sql` | 1.8 KB | 加列 + 改列 | — | `li_order_package` 3 列 + 3 列改可空 | 商家**发货改造**（整单/拆单/无需配送） |

### 6.1 `appointment.sql` — 预约服务（一次新增 9 张表）

建表顺序即业务链路：商品扩展 → 时段模板 → 时段库存 → 订单扩展 → 工单 → 核销码 → 服务人员 → 门店配置 → 系统表单。

| 表 | 列数 | 作用 |
| --- | --- | --- |
| `li_appointment_goods_ext` | 26 | 一个商品一条：服务方式 `serviceModes`(IN_STORE/ON_SITE)、可约日期 `bookableDateMode`/`customWeekdays`、提前预约 `advanceBookingHours`、取消规则 `cancelMode`/`cancelHours`、表单 `systemFormId`、时长 `serviceDurationMinutes`、时段划分 `slotDivisionMode`、`showRemainingQty` |
| `li_appointment_slot_template` | 14 | 按 SKU 定义可约时段（`slotStartTime`/`slotEndTime`/`goodsId`/`skuId`） |
| `li_appointment_slot_stock` | 15 | 日期 × 时段库存（`slotDate`/`availableQty`） |
| `li_appointment_order_ext` | 24 | 订单预约信息：`orderSn`/`slotStockId`/`formAnswerJson`/`cancelPolicySnapshot`/`serviceAddressSnapshot`/`refundedAmount` |
| `li_appointment_work_order` | 18 | 服务工单（`workOrderSn`/`staffId`/`serviceStatus`/`appointmentTime`） |
| `li_appointment_verification_code` | 16 | 到店核销码（`seqNo`/`verifiedByUserId`/`verifiedTime`/`orderItemSn`） |
| `li_appointment_service_staff` | 13 | 服务人员（`clerkUserId` 指向 `li_clerk`、`idPhotoUrl`、`sortOrder`） |
| `li_appointment_store_config` | 11 | 门店级开关（`acceptOrderEnabled`/`workOrderVisible`/`configJson`） |
| `li_appointment_system_form` | 10 | 自定义表单模板（`formSchema` JSON） |

另有 6 条 `INSERT INTO li_store_menu`（`appointment.sql:257-410`）：先 `UPDATE` 把旧菜单改名为「商品设置」，再按 `parent.name='goods-settings'` 挂「到店服务」「上门服务」等二级菜单，`permission` 形如 `/store/appointment/settings/in-store*`。**写的是店铺菜单表 `li_store_menu`，不是平台 `li_menu`** —— 商家后台菜单表是全局共享的那棵（无 `store_id`），见第 4 节。

### 6.2 `distribution_v2.sql` — 分销重构（改动最大）

新增 12 张表：

`li_distribution_grade`(17) 五级等级与升级条件、`li_distribution_grade_history`(13) 等级变更历史、`li_distribution_customer_relation`(21) 客户归属关系（`bindMode`/`relationStatus`/`expireAt`/`permanentAt`/`starred`）、`li_distribution_customer_relation_log`(18) 关系变更前后快照、`li_distribution_wallet_log`(21) 佣金钱包流水（`idempotentKey` 幂等、before/after 四组余额）、`li_distribution_share_event`(15) 分享埋点、`li_distribution_visit_event`(13) 访问埋点、`li_distribution_recruit_application`(23) 招募申请审核、`li_distribution_stats_daily_distributor`(20) 分销员日统计、`li_distribution_import_batch`(14)/`li_distribution_import_item`(17) 批量导入、`li_distribution_bank_card`(11) 收款银行卡。

扩 `li_distribution`：`grade_id`、`parent_distribution_id`、`invite_code`(唯一键)、`join_time`、`valid_sales_amount`、`valid_commission_amount`、`valid_customer_count`、`invite_count`、`withdrawal_frozen`、`withdrawn_total`、`version` + 5 个索引。
扩 `li_distribution_order`：`invite_distribution_id`/`invite_distribution_name`（二级分销奖励）、`performance_distributor_id`（业绩归属）、`self_purchase`、`payment_time`、`commission_pool`、`relation_snapshot`、`pay_snapshot`、`invite_commission`、`invite_sell_back_rebate`、`settle_time` + 6 个索引（含 `uk_do_order_item_sn` 唯一）。
扩 `li_distribution_cash`：`audit_user_id`、`audit_remark`、`reject_reason`、`before_can_rebate`、`version`。

**删除**（v1 遗留）：表 `li_distribution_invite_relation`、`li_distribution_reward_order`、`li_distribution_selected_goods`、`li_distribution_recruit_field`、`li_distribution_recruit_plan`、`li_distribution_recruit_plan_goods`、`li_distribution_recruit_application_answer`；列 `li_distribution.name/id_number/settlement_bank_account_name/settlement_bank_account_num/settlement_bank_branch_name`（收款信息迁到 `li_distribution_bank_card`）、`li_distribution_grade.condition_match_mode/grade_state`、`li_distribution_goods.quantity`。

即：**v1 的「邀请关系表 + 奖励订单表 + 选品表 + 招募方案表」整套被「等级制 + 客户关系表 + 钱包流水 + 招募申请表 + 银行卡表」替代**，分销从「两级返佣」升级为「五级等级 + 永久/限时客户归属 + 幂等钱包账本 + 审核流」。

### 6.3 其余四个小脚本

- `li_card_key.sql`：卡密商品卡池，16 列，状态机 `UNUSED → RESERVED（拼团预占，已绑 order_sn/order_item_sn/member_id，allocated_time 仍 NULL）→ ALLOCATED（发卡，写 allocated_time）`，`VOIDED` 终态不可回收；可售库存 = `COUNT(status='UNUSED' AND delete_flag=0)`。
- `li_goods_search_param.sql`：`li_goods_search_param` 5 列（`goods_id`/`param_name`/`param_value`/`param_sort`），纯派生数据、物理删除、**不带审计列**（实体也只继承 `BaseIdEntity`）。硬约束写在注释里：`goods_id` 必须与 `li_goods_sku.goods_id` 同为 `varchar(255) utf8mb3_general_ci`，改 `utf8mb4` 会因排序规则冲突报 MySQL 1267，改 `bigint` 会让 `idx_..._lookup` 的 `goods_id` 段失效。
- `li_member_coupon_live_room.sql`：`li_member_coupon` 加 `live_room_id`、`live_room_name`，标记「直播间领取」。注释点明缺列会让买家端券列表接口直接 500（「服务器繁忙」），脚本用 `information_schema` 判断 + `PREPARE` 做成可重复执行。
- `li_order_delivery_upgrade.sql`（2026-08-13, Mike）：`li_order_package` 加 `fulfillment_mode`（`WHOLE|SPLIT|NO_DELIVERY`）、`delivery_remark`（无需配送说明）、`logistics_time`（本批次发货时间），并把 `logistics_no`/`logistics_code`/`logistics_name` 改为可空 —— 因为「无需配送」和「整单发货」场景没有物流单号。实体 `OrderPackage` 已有 `fulfillmentMode`/`deliveryRemark`/`logisticsTime`，代码与脚本同步。

### 6.4 脚本与实体的核对结果

| 脚本建的表 | 实体对齐情况 |
| --- | --- |
| 9 张 `li_appointment_*` | **列数与列名 100% 对齐**（26/14/15/24/13/18/16/11/10 全等） |
| `li_card_key` | 16 = 16，对齐 |
| `li_goods_search_param` | 5 = 5，对齐（4 列 + id） |
| `distribution_v2` 的 11 张 | 10 张对齐；`li_distribution_stats_daily_distributor` **无实体** |

发现的不一致（真问题，不是命名风格差异）：

1. `li_distribution_grade.is_default`：SQL 建了列，`DistributionGrade` 没有对应字段，该列永远是默认值 → 「默认等级」实际不可用。
2. **`version` 乐观锁列全部没接上**：`li_distribution.version`、`li_distribution_cash.version`、`li_distribution_customer_relation.version` 三处 SQL 有列，三个实体都没有 `version` 字段、也没有 `@Version`，MyBatis-Plus 乐观锁插件不会生效 → 并发下「佣金余额/关系变更」只剩数据库默认行为兜底。
3. `li_distribution_stats_daily_distributor` 只有表没有 ORM 实体，读它只能走原生 SQL（或该统计未落地）。
4. 列名映射靠 `@TableField` 硬纠：`li_distribution_grade` 的 `grade_sort / product_commission_rate / sales_enabled / commission_enabled / invite_enabled` ↔ 实体 `sortOrder / goodsCommissionRate / enableSalesCondition / enableCommissionCondition / enableInviteCondition`；`li_distribution_recruit_application` 的 `audit_mode_snapshot / plan_version_no / apply_form_snapshot` ↔ `auditMode / planVersion / applyFormSnapshot`。照实体字段名手写 SQL 必然报「Unknown column」。

### 6.5 master 相对上一个 tag 多出的能力（由增量脚本反推）

1. **预约服务（到店/上门）**：9 张表 + 商家后台 6 个菜单项，商品级服务配置、时段库存、工单、核销码闭环 —— 全新业务域，旧 tag 完全没有。
2. **分销 v2**：等级体系、客户归属关系与变更审计、幂等钱包账本、分享/访问埋点、招募审核、批量导入、银行卡账户；同时**废弃 v1 的 7 张表**（不向后兼容）。
3. **卡密商品**：`li_card_key` + `RESERVED` 预占状态，支撑拼团场景的先占后发。
4. **搜索参数筛选**：`li_goods_search_param` 独立倒排表，参数 selector 不再依赖 ES 聚合。
5. **直播带货闭环补口**：优惠券带直播间来源字段。
6. **装修主题色**：`li_menu` 新增「主题色」三级菜单（`path=themeSetting`，权限串 `/manager/setting/setting*`）。
7. **发货模型重构**：`li_order_package` 支持整单发货/拆单发货/无需配送三种履约模式，物流字段放宽为可空。


## 7. 非表类与一致性问题

### 7.1 在 `entity/dos` 下但没有 `@TableName` 的类

| 类 | 模块 | 性质 |
| --- | --- | --- |
| `BasePromotions` | promotion | 抽象基类（`Coupon`/`Seckill`/`Pintuan` 等继承，`storeId`/`storeName`/`promotionName`/`startTime`/`endTime`/`scopeType`/`scopeId` 来自这里），自身不落表 |
| `GoodsIndex` | search | Elasticsearch 文档模型（`implements Serializable`，无注解），字段如 `goodsId`/`storeId`/`skuId` 走 ES 索引 `goods` |
| `GoodsRelatedInfo` | search | 搜索聚合结果的 POJO（`categories`/`brands`/`paramOptions`），不落库 |
| `GoodsSearchAttribute` | search | 商品属性值对象（`type`/`nameId`/`valueId`/`sort`），不落库 |

### 7.2 命名与结构上的坑

- `li_s_platform_view_data`（`PlatformViewData`）：唯一带 `li_s_` 前缀的表，且 `storeId` 默认 `-1` 表示平台流量，与营销域 `0` 的约定不一致。
- 类名与表名不同名：`StoreClerkRole` → `li_clerk_role`、`StoreDepartmentRole` → `li_store_department_role`、`Clerk` → `li_clerk`。按类名 grep 表名会漏。
- `li_clerk.roleIds` / `li_admin_user.roleIds` 是逗号串**冗余**列，真实授权在 `li_clerk_role` / `li_user_role` 关联表，两处可能不一致（`StoreRoleServiceImpl` 同时维护）。
- 34 张表只有 `id` 没有审计列（`BaseIdEntity`）：`li_distribution_goods`、`li_distribution_order`、`li_category_brand`、`li_category_parameter`、`li_goods_gallery`、`li_goods_search_param`、`li_specification`、`li_studio_commodity`、`li_wholesale`、`li_clerk_role`、`li_goods_collection`、`li_member_points_history`、`li_member_receipt`、`li_member_sign`、`li_store_message`、`li_after_sale_log`、`li_order_log`、`li_store_flow`、`li_feedback`、`li_user_role`、`li_procurement_inbound_item`、`li_procurement_order_item`、`li_member_coupon_sign`、`li_hot_words_history`、`li_sms_reach`、`li_sms_sign`、`li_sms_template`、`li_member_statistics_data`、`li_s_platform_view_data`、`li_bill`、`li_store_detail`、`li_app_version`、`li_recharge`、`li_wallet_log`。
- 11 张表无任何时间字段（纯关联/配置表）：`li_goods_gallery`、`li_goods_search_param`、`li_specification`、`li_studio_commodity`、`li_wholesale`、`li_clerk_role`、`li_system_log`、`li_user_role`、`li_procurement_inbound_item`、`li_sms_sign`、`li_sms_template`。
- `@TableField` 显式列名共 20 处，说明「字段名=列名」的假设不成立，取数必须看别名：
  - `li_distribution_goods`.`authStatus` → `auth_status`
  - `li_distribution_goods`.`authRemark` → `auth_remark`
  - `li_distribution_grade`.`sortOrder` → `grade_sort`
  - `li_distribution_grade`.`enableSalesCondition` → `sales_enabled`
  - `li_distribution_grade`.`enableCommissionCondition` → `commission_enabled`
  - `li_distribution_grade`.`enableInviteCondition` → `invite_enabled`
  - `li_distribution_grade`.`goodsCommissionRate` → `product_commission_rate`
  - `li_distribution_order`.`directCommission` → `rebate`
  - `li_distribution_recruit_application`.`planVersion` → `plan_version_no`
  - `li_distribution_recruit_application`.`applySource` → `apply_source`
  - `li_distribution_recruit_application`.`auditMode` → `audit_mode_snapshot`
  - `li_distribution_recruit_application`.`applyFormSnapshot` → `apply_form_snapshot`
  - `li_category_brand`.`categoryId` → `category_id`
  - `li_category_brand`.`brandId` → `brand_id`
  - `li_category_parameter`.`categoryId` → `category_id`
  - `li_category_parameter`.`parameterId` → `parameter_id`
  - `li_gift_card_cash_create_batch`.`batchRemark` → `batch_name`
  - `li_gift_card_cash_create_batch`.`createUserName` → `create_user_name`
  - `li_gift_card_cash_create_batch`.`createUserMobile` → `create_user_mobile`
  - `li_store_detail`.`ddCode` → `dd_code`

### 7.3 表在 SQL 里但无实体（或反之）

- `li_distribution_stats_daily_distributor`：`distribution_v2.sql:368-393` 建表（20 列，按 `stat_date + distributor_id` 唯一，日维度分销统计快照，注释明确「由日结任务幂等写入」），Java 侧**无实体** → 只能走原生 SQL 读写，MyBatis-Plus 的通用 Mapper 用不上。
- `li_distribution_grade.is_default`（SQL 有列、`DistributionGrade` 无字段）：实体缺字段意味着「默认等级」既读不出也改不了，升级条件里若依赖它必然取到库默认值。
- **乐观锁空转**：`li_distribution.version`、`li_distribution_cash.version`、`li_distribution_customer_relation.version` 三处 SQL 都建了 `version` 列，但对应实体既无 `version` 字段也无 `@Version` 注解 → MyBatis-Plus `OptimisticLockerInnerInterceptor` 不接管，并发扣佣金/改关系时是纯「后写覆盖」。
- `BasePromotions` 的字段（`storeId`、`storeName`、`scopeType`…）在每张营销表里物理重复，属于继承复用，不是冗余设计错误。
