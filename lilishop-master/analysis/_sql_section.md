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
