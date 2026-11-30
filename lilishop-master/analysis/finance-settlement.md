# lilishop 4.3 资金 / 结算 / 账单 / 提现代码分析

- 代码基线：`E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\lilishop-master`（Spring Boot 4 + MyBatis-Plus，B2B2C 多商户）
- 方法：全量静态阅读（未启动服务、未连库）。表结构以实体注解 `@TableName` + 字段为准；`DB/` 目录只有升级脚本（`DB/升级sql/*.sql`），**没有全量建表 SQL**，所以列名/索引一律从实体与 Mapper 反推。
- 引用格式：`路径:行号`，路径相对项目根。

---

## 0 结论摘要

| 能力 | 现状 | 证据 |
|---|---|---|
| 账单出账（按店铺结算周期自动生成） | **有**，每日 0 点任务触发，店铺级 `settlement_cycle`（每月若干天），区间 `[上次结算日, now]` | `manager-api/src/main/java/cn/lili/timetask/handler/impl/order/OrderEveryDayTaskExecute.java:309-327` |
| 账单汇总口径 | **有**，从 `li_store_flow` 按 `bill_time ∈ [start,end)` 聚合 PAY / REFUND 两段 | `framework/src/main/java/cn/lili/modules/store/serviceimpl/BillServiceImpl.java:103-158` |
| 账单状态流转 | **只有 3 态**：OUT（已出账）→ CHECK（商家核对）→ COMPLETE（平台点"支付"）；无驳回、无重出账 | `framework/src/main/java/cn/lili/modules/store/entity/enums/BillStatusEnum.java:14,18,22` |
| 结算打款 | **缺失**。平台"支付结算单"只写 `pay_time` + 状态位，不生成打款单、不回单、不扣资金账户 | `BillServiceImpl.java:216-231` |
| 店铺钱包 / 商家余额 | **完全不存在**（全项目无 `StoreWallet`/`StoreWithdrawApply`） | 全库 glob 结果；只有 `li_member_wallet`、`li_member_withdraw_apply` |
| 商家提现 | **不存在**；提现只服务 C 端会员余额 | `framework/src/main/java/cn/lili/modules/wallet/serviceimpl/MemberWalletServiceImpl.java:265-319` |
| 平台佣金费率 | **商品末级分类级** `Category.commissionRate`，非店铺级、非全局配置 | `framework/src/main/java/cn/lili/modules/goods/entity/dos/Category.java:52`、`framework/src/main/java/cn/lili/modules/order/cart/render/impl/CommissionRender.java:70-71` |
| 支付单 / 支付渠道表 | **不存在** `PaymentLog` 表与 `PaymentChannel` 实体；`PaymentLog` 是 `li_order` 的只读 VO | `framework/src/main/java/cn/lili/modules/order/order/mapper/OrderMapper.java:76-77` |
| 退款按店铺回滚 | **有**，入口 `RefundSupport.refund()`，落账在 `StoreFlowServiceImpl.refundOrder()`；但**部分退款不写 `bill_time` → 账单漏抵扣** | `framework/src/main/java/cn/lili/modules/payment/kit/RefundSupport.java:46-73`、`StoreFlowServiceImpl.java:238-248` |
| README 标 "🔜 规划中" 的四张报表 | **代码已全部实现**（平台经营报表 / 店铺结算汇总 / 支付方式汇总 / 结算台账 / 店铺周期汇总 + Excel 导出），README 未同步 | `manager-api/src/main/java/cn/lili/controller/manager/finance/FinanceManagerController.java:73-119` |

一句话：**出账有、对账有、打款没有；报表有、口径与账单不一致；C 端提现完整、B 端提现为空白。**

---

## 1 账单（Bill）

### 1.1 类清单

| 用途 | 文件 |
|---|---|
| 实体 | `framework/src/main/java/cn/lili/modules/store/entity/dos/Bill.java`（`@TableName("li_bill")`，继承 `BaseIdEntity`） |
| 状态枚举 | `framework/src/main/java/cn/lili/modules/store/entity/enums/BillStatusEnum.java` |
| 查询参数 | `framework/src/main/java/cn/lili/modules/store/entity/dto/BillSearchParams.java` |
| 汇总 DTO（**死代码**） | `framework/src/main/java/cn/lili/modules/store/entity/dto/BillDTO.java`（全项目零引用） |
| 列表 VO | `framework/src/main/java/cn/lili/modules/store/entity/vos/BillListVO.java` |
| 服务实现 | `framework/src/main/java/cn/lili/modules/store/serviceimpl/BillServiceImpl.java` |
| Mapper | `framework/src/main/java/cn/lili/modules/store/mapper/BillMapper.java` |
| 管理端 | `manager-api/src/main/java/cn/lili/controller/manager/store/BillManagerController.java`（`/manager/order/bill`） |
| 商家端 | `manager-api/src/main/java/cn/lili/controller/seller/member/BillStoreController.java`（`/store/order/bill`） |
| 财务中心 | `manager-api/src/main/java/cn/lili/controller/manager/finance/FinanceManagerController.java`（`/manager/finance`）、`manager-api/src/main/java/cn/lili/controller/seller/finance/FinanceStoreController.java`（`/store/finance`） |

### 1.2 字段含义（`Bill.java`）

| 行 | 字段 | 含义 |
|---|---|---|
| 41 | `sn` | 账单号，生成规则 `SnowFlake.createStr("B")`（`BillServiceImpl.java:86`） |
| 45 / 49 | `startTime` / `endTime` | 结算区间（含头不含尾，见 1.4） |
| 56 | `billStatus` | OUT / CHECK / COMPLETE |
| 59 / 62 | `storeId` / `storeName` | 店铺 |
| 67 | `payTime` | 平台标记"已付款"的时间（无任何支付凭证） |
| 70 / 73 / 76 / 79 | `bankAccountName` / `bankAccountNumber` / `bankName` / `bankCode` | 结算账户快照，来自店铺资质（`BillServiceImpl.java:73-80`） |
| 82 | `orderPrice` | 周期内订单付款总额 = `SUM(final_price) WHERE flow_type='PAY'` |
| 85 | `refundPrice` | 周期内退款总额 = `SUM(final_price) WHERE flow_type='REFUND'` |
| 88 | `commissionPrice` | 平台收取佣金（PAY 段） |
| 91 | `refundCommissionPrice` | 退佣返还（REFUND 段佣金） |
| 94 / 97 | `distributionCommission` / `distributionRefundCommission` | 分销支出 / 退分销 |
| 100 / 103 | `siteCouponCommission` / `siteCouponRefundCommission` | 平台券补贴 / 退券补贴 |
| 106 / 109 | `pointSettlementPrice` / `pointRefundSettlementPrice` | 积分抵扣结算 / 退 |
| 112 / 115 | `kanjiaSettlementPrice` / `kanjiaRefundSettlementPrice` | 砍价补贴 / 退 |
| 118 / 121 | `giftCardSubsidy` / `giftCardRefundSubsidy` | 礼品卡补贴 / 退 |
| 135 | `billPrice` | **最终结算金额**（注意：不是 `payPrice`，全库无 `payPrice` 字段） |

结算公式（`Bill.java:124-133` 注释，与代码一致）：

```
billPrice = orderPrice - refundPrice - commissionPrice + refundCommissionPrice
          - distributionCommission + distributionRefundCommission
          + siteCouponCommission - siteCouponRefundCommission
          + giftCardSubsidy - giftCardRefundSubsidy
          + kanjiaSettlementPrice + pointSettlementPrice
```

`BillServiceImpl.initBillPrice()` 里逐字段搬运（`:115-153`），最终 `billPrice = orderBill.billPrice - refundBill.billPrice`（`:156-158`）。

> 遗留注释不一致：`Bill.java:55` 的 Schema 写 "OUT/CHECK/EXAMINE/PAY"，`BillListVO.java:40` 写 "OUT/RECON/PASS/PAY"，都与枚举不符（`BillStatusEnum` 只有 OUT/CHECK/COMPLETE）。前端若按注释枚举渲染会漏态。

### 1.3 出账周期与触发链（关键）

链路：

```
TimedTaskScheduler.runEveryDay()             manager-api/src/main/java/cn/lili/timetask/config/TimedTaskScheduler.java:33-36
  └ @Scheduled(cron = "${lili.schedule.every-day-cron:0 0 0 * * ?}")   :33
    └ TimedTaskJobHandler.everyDayExecuteJobHandler()                  manager-api/src/main/java/cn/lili/timetask/TimedTaskJobHandler.java:58-70
      └ OrderEveryDayTaskExecute.execute()                             OrderEveryDayTaskExecute.java:91-140
        ├ updateProfitSharingStatus()   :127   （解冻分账 → 写 bill_time=NOW()）
        └ createBill()                  :134
```

`createBill()`（`OrderEveryDayTaskExecute.java:309-327`）：

1. `day = DateUtil.date().dayOfMonth()`（`:311`）——**按"每月几号"匹配**。
2. `storeDetailService.getSettlementStore(day)`（`:314`）→ `StoreDetailMapper.getSettlementStore()`：
   ```sql
   SELECT store_id, settlement_day FROM li_store_detail
   WHERE settlement_cycle LIKE concat(#{day},',%') OR ... OR settlement_cycle = #{day}
   ```
   （`framework/src/main/java/cn/lili/modules/store/mapper/StoreDetailMapper.java:70-75`）
3. `storeId + settlementDay(上次结算日) + endTime=now` 调 `billService.createBill()`（`:317-322`）。
4. 回写 `settlement_day = now`（`:325`，`StoreDetailMapper.java:83-84`）。

配置字段：`StoreDetail.settlementCycle`（逗号分隔的日期数字，`framework/src/main/java/cn/lili/modules/store/entity/dos/StoreDetail.java:142`）、`StoreDetail.settlementDay`（上次结算时间，`:147`，构造默认 `now`，`:195`）。

要点与陷阱：

- **周期 = 店铺级、每月多日、区间滚动**：区间是 `[上次 settlement_day, now]`，不是自然月。店铺若把 `settlement_cycle` 设为空，`getSettlementStore` 永远不会命中 → **永不出账**，且无任何告警。
- **手动触发存在**：`POST /manager/setting/timedTask/trigger/ORDER_CREATE_BILL` → `executeCreateBill()`（`manager-api/src/main/java/cn/lili/controller/manager/setting/TimedTaskManagerController.java:83,109`、`OrderEveryDayTaskExecute.java:168-170`）。但**没有"指定店铺/指定区间"的补账接口**，也没有 `BillManagerController` 侧的手动出账入口（`BillManagerController.java` 全文仅 get/list/getStoreFlow/pay/download）。
- **"立即结算"是空实现**：`BillServiceImpl.immediatelyBill()` 方法体整段被注释（`BillServiceImpl.java:171-190`），调用即静默返回。

### 1.4 一笔账单如何从订单流水汇总

`BillServiceImpl.createBill()`（`:62-91`）→ `initBillPrice()`（`:103-158`）：

```
getOrderBill(BillSearchParams{storeId, flowType=PAY,    startTime, endTime})   :132-137
getRefundBill(BillSearchParams{storeId, flowType=REFUND, startTime, endTime})  :106-111
```

两个聚合 SQL 在 `framework/src/main/java/cn/lili/modules/order/order/mapper/StoreFlowMapper.java`：

- `getOrderBill()`（`:112-121`）：`SUM(final_price) orderPrice, SUM(commission_price) commissionPrice, SUM(distribution_rebate) distributionCommission, SUM(site_coupon_commission), SUM(gift_card_subsidy_price), SUM(point_settlement_price), SUM(kanjia_settlement_price), SUM(bill_price)`
- `getRefundBill()`（`:95-103`）：同名字段取自 REFUND 段
- 时间过滤条件来自 `BillSearchParams.queryWrapper()`（`framework/src/main/java/cn/lili/modules/store/entity/dto/BillSearchParams.java:68`）：`bill_time >= startTime AND bill_time < endTime`（另加 `store_id`、`flow_type`）。

**`bill_time` 是唯一结算闸门，但它在 4 个地方被写、语义互相冲突：**

| 场景 | 写法 | 位置 | 效果 |
|---|---|---|---|
| 支付成功建 PAY 流水 | `billTime = now + 180 天` | `StoreFlow.java:235-237`（注释"默认结算时间180天"） | 设计意图：T+180 才可结算 |
| 每日分账任务解冻 | `SET bill_time = NOW()`（条件：该订单所有 item 的 `after_sale_status = 'EXPIRED'`，即售后窗口关闭） | `StoreFlowMapper.java:41-59`，由 `StoreFlowServiceImpl.updateProfitSharingStatus():297` 调用 | **直接覆盖 +180 天**，实际结算权 = 售后窗口关闭当天 |
| 订单取消 | PAY 与 REFUND 流水都 `billTime = now` | `StoreFlowServiceImpl.java:114-118`、`:124` | 一进一出，账单净额 0 |
| 售后退款（全退） | 原 PAY 流水与 REFUND 流水都 `billTime = now` | `StoreFlowServiceImpl.java:217`、`:220`、`:234`、`:237` | 正确抵扣 |
| 售后退款（部分退） | **REFUND 流水不写 `billTime`** | `StoreFlowServiceImpl.java:238-248` | **bill_time 为 NULL → 永远不进任何账单 → 商家多结、平台少收**（见 §5.4 P0 缺陷） |

补充：`OrderSetting.autoReceive / autoEvaluation / closeAfterSale / closeComplaint` 决定上面几个窗口天数（`OrderEveryDayTaskExecute.java:192,220,260,278`），间接决定"何时可结算"。

### 1.5 状态流转

```
[每日任务 createBill] → OUT(已出账)
OUT --商家 PUT /store/order/bill/check/{id}--> CHECK(已核对/已对账)
CHECK --平台 PUT /manager/order/bill/pay/{id}--> COMPLETE(已完成, pay_time=now)
```

证据：
- 出账置 OUT：`BillServiceImpl.java:73`
- `check()`：校验 `billStatus == OUT`（`:202`）+ 角色必须 `STORE`（`:206`）→ 置 CHECK（`:211`）
- `complete()`：校验 `billStatus == CHECK`（`:219`）+ 角色必须 `MANAGER`（`:223`）→ `payTime=now` + COMPLETE（`:228-229`）
- 枚举：`BillStatusEnum.java:14,18,22`

缺：无 REFUSE/驳回、无"重新出账"、无差异调整（商家只能核对不能提异议）、无并发控制（`complete` 用读-改-写，两个管理员同时点会都成功、`pay_time` 被覆盖）。

### 1.6 端上入口

| 端 | 方法 | URL | 逻辑 |
|---|---|---|---|
| 管理 | `BillManagerController.java:49` | `GET /manager/order/bill/getByPage` | `billService.billPage()` → `BillMapper.queryBillPage`（注解 SQL，`BillMapper.java:29-30`） |
| 管理 | `BillManagerController.java:57` | `GET /manager/order/bill/{id}/getStoreFlow` | 按账单区间查流水（`StoreFlowServiceImpl.getStoreFlow(id,...):280`，内部用 `bill.getStartTime/EndTime` 过滤 `bill_time`，`StoreFlowServiceImpl.java:348-355`） |
| 管理 | `BillManagerController.java:64` | `PUT /manager/order/bill/pay/{id}` | `complete()` = 置 COMPLETE |
| 管理 | `BillManagerController.java:72` | `GET /manager/order/bill/downLoad/{id}` | `financeExportService.exportBill()`（`BillServiceImpl.java:238-240`） |
| 商家 | `BillStoreController.java:44` | `GET /store/order/bill/getByPage` | 强制 `storeId` 为自己的（`:45-46`） |
| 商家 | `BillStoreController.java:61` | `GET /store/order/bill/{id}/getStoreFlow` | 同上，先 `OperationalJudgment.judgment` 越权校验 |
| 商家 | `BillStoreController.java:77` | `PUT /store/order/bill/check/{id}` | `check()` |
| 商家 | `BillStoreController.java:86` | `GET /store/order/bill/downLoad/{id}` | 导出 |

### 1.7 账单域缺陷（按严重度）

1. **无打款事实**：`complete()` 只改状态（`BillServiceImpl.java:216-231`），没有打款单号、银行回单、付款账户、手续费字段，也没有任何资金账户扣减。财务上"已付款"不可审计。
2. **出账无幂等**：`createBill()` 不去重、无唯一约束校验、无分布式锁；`updateSettlementDay` 与 `createBill` 不同事务（`OrderEveryDayTaskExecute.java:322-325`），若 `createBill` 成功而回写失败，次日会**重复出账同一区间**。
3. **`initBillPrice` 潜在 NPE**：`:156` 直接解引用 `orderBill` / `refundBill`，前面的 null 判断（`:113`、`:139`）形同虚设。
4. **审计字段缺失**：账单没有结算周期标签（如 2026-11）、没有账单版本、没有操作人（`check`/`complete` 不记录谁操作）。
5. **`BillDTO` 死代码**（`framework/src/main/java/cn/lili/modules/store/entity/dto/BillDTO.java`），`immediatelyBill` 空实现。

---

## 2 店铺流水 StoreFlow

实体：`framework/src/main/java/cn/lili/modules/order/order/entity/dos/StoreFlow.java`（`@TableName("li_store_flow")`，260 行）。

### 2.1 字段分组

| 组 | 字段（行号） |
|---|---|
| 单据键 | `sn:46`、`orderSn:49`、`orderItemSn:52`、`refundSn:55` |
| 归属 | `storeId:58`、`storeName:61`、`memberId:64`、`memberName:67` |
| 商品快照 | `goodsId:71`、`goodsName:74`、`skuId:77`、`image:80`、`categoryId:83`、`specs:86`、`num:150` |
| 类型 | `flowType:93`（PAY / REFUND）、`orderPromotionType:99` |
| 补贴/让利 | `pointSettlementPrice:102`、`kanjiaSettlementPrice:105`、`flashDiscountSubsidy:108`、`nthItemSubsidy:111`、`siteCouponPrice:114`、`siteCouponPoint:117`、`siteCouponCommission:120`、`giftCardSubsidyPrice:123` |
| 分账 | `distributionRebate:126`、`commissionPrice:129`、`finalPrice:132`（用户实付现金，已扣礼品卡）、`settlementBasePrice:135`（计费基数）、`billPrice:138`（商家入账） |
| 支付 | `transactionId:141`、`paymentName:147` |
| 结算/分账状态 | `billTime:163`、`fullRefund:166`、`profitSharingStatus:172`、`profitSharing:175`（JSON） |

### 2.2 金额口径（构造器 `StoreFlow(Order, OrderItem, FlowTypeEnum)`，`:178`）

- `siteCouponPoint = 100 - priceDetail.siteCouponPoint`（`:200`）
- `siteCouponCommission = siteCouponPrice * siteCouponPoint / 100`（`:204`）
- `finalPrice = priceDetail.flowPrice`（`:211`）
- `settlementBasePrice`：有礼品卡 = `finalPrice + giftCardSubsidyPrice`，否则 = `finalPrice`（`:212-214`）
- `commissionPrice = priceDetail.platFormCommission`（`:215`）、`distributionRebate`（`:216`）、`billPrice = priceDetail.billPrice`（`:217`）
- 营销补贴汇总 `applyMarketingSubsidy()`（`:229`，定义 `:241-259`）：从 `discountPriceDetail` 汇总 `FLASH_DISCOUNT` / `NTH_ITEM_DISCOUNT`
- PAY 时 `billTime = now + 180 天`（`:235-237`）

上游口径：`framework/src/main/java/cn/lili/modules/order/order/entity/dto/PriceDetailDTO.java`
- `commissionSettlementBase()`：`:185-191`
- `recount()`：`:196-221`，其中 `platFormCommission = settlementBase * point / 100`（`:210-212`），`settlementPrice > 0` 时 `billPrice = settlementPrice`（`:215-216`），否则 `billPrice = settlementBase - platFormCommission - distributionCommission`（`:219`）

### 2.3 何时写入（3 条路径，全在 `StoreFlowServiceImpl`）

| 触发 | 方法 | 行 | 写入内容 |
|---|---|---|---|
| 支付成功 | `payOrder(orderSn)` | `:85-99` | 每个 `OrderItem` 一条 PAY 流水；`saveProfitSharing()`（`:94`）写分账 JSON、状态 `WAIT_COMPLETE` |
| 订单取消/超时关单 | `orderCancel(orderSn)` | `:102-128` | 原 PAY 流水：`bill_time=now`、`profitSharingStatus=ORDER_CANCEL`、`fullRefund=true`；再逐 item 生成 REFUND 流水（`bill_time=now`） |
| 售后退款 | `refundOrder(AfterSale)` | `:137-255` | 生成 REFUND 流水，按 `orderItemSn + PAY` 找原流水分摊（`:158-159`） |

调用方：
- 支付：`OrderServiceImpl.payOrder()`（`framework/src/main/java/cn/lili/modules/order/order/serviceimpl/OrderServiceImpl.java:504-542`，流水分录在 `:523`）← `OrderCashier.java:98` / `TradeServiceImpl.java:172`（支付回调）
- 取消：订单取消任务/接口（`CancelOrderTaskExecute`）
- 退款：`RefundSupport.refund()`（见 §5）

分账明细写入：`saveProfitSharing()`（`StoreFlowServiceImpl.java:365-385`）→ `StoreFlowProfitSharingDTO{storePrice=billPrice, platformPrice=commissionPrice, distributionPrice=distributionRebate, price=finalPrice, subsidies=siteCouponCommission+giftCardSubsidyPrice}`，`status=WAIT_COMPLETE`。

### 2.4 查询口径

- 账单明细：`getStoreFlow(id, flowType, pageVO)`（`:280`）用 Bill 的 `storeId + [startTime,endTime)` 过滤 `bill_time`（`generatorQueryWrapper():348-355`）。
- 分账解冻：`updateProfitSharingStatus()`（`:297`）→ `completeList()`（`StoreFlowMapper.java:61-77`）+ `distributionOrderService.completeOrder()` + 批量 UPDATE（`:41-59`）。

---

## 3 钱包 / 提现

### 3.1 事实：只有 C 端会员钱包

- 钱包实体：`framework/src/main/java/cn/lili/modules/wallet/entity/dos/MemberWallet.java`（`@TableName("li_member_wallet")`）：`memberName:25`、`memberId:28`、`memberWallet:31`（可用余额）、`memberFrozenWallet:34`（冻结）、`walletPassword:37`
- 流水实体：`framework/src/main/java/cn/lili/modules/wallet/entity/dos/WalletLog.java`（`li_wallet_log`）
- 提现申请：`framework/src/main/java/cn/lili/modules/wallet/entity/dos/MemberWithdrawApply.java`（`li_member_withdraw_apply`）：`applyMoney:33`、`applyStatus:39`、`memberId:42`、`inspectRemark:49`、`inspectTime:55`、`sn:58`、`realName:64`、`connectNumber:69`、`errorMessage:75`、`outBillNo:78`、`wechatPackage:81`
- **全项目不存在 `StoreWallet` / `StoreWithdrawApply` / 店铺余额表**。商户货款没有"入账到哪里"的账户实体，这是二开最大的结构性空洞。

### 3.2 状态机

`framework/src/main/java/cn/lili/modules/wallet/entity/enums/WithdrawStatusEnum.java`

```
APPLY(13) ──审核通过──> VIA_AUDITING(17) ──打款成功──> WAIT_USER_CONFIRM(36) ──用户确认收款──> SUCCESS(40)
   │                         └──打款失败──> ERROR(44) ──> 冻结退回
   └──审核拒绝──> FAIL_AUDITING(26) ──> 冻结退回（D_FAIL_AUDITING:31 为退款中态）
```

### 3.3 完整时序（代码级）

1. **申请**：`MemberWalletServiceImpl.applyWithdrawal(price, realName, connectNumber)`（`:265-319`）
   - 校验 `0 < price <= 1,000,000`（`:267`）
   - 读 `SettingEnum.WITHDRAWAL_SETTING`（`:278-279`），校验最低提现额 `minPrice`（`:282`）
   - 落 `MemberWithdrawApply`，`sn = "W" + SnowFlake`（`:287-304`）
   - **余额转冻结**：`reduceWithdrawal()` → `moveWalletToFrozen`（`:307`、`:153-166`：SQL 原子扣减，行数 0 则余额不足）
   - 发 MQ `memberTopic:MEMBER_WITHDRAWAL`（`:310-316`）
   - 是否需审核由 `WithdrawalSetting.apply` 决定（`:295-299`）：不需要审核直接置 `VIA_AUDITING` 走打款
2. **审核（平台端）**：`MemberWithdrawApplyServiceImpl.audit(applyId, result, remark)`（`:68-105`）
   - 校验冻结金额 ≥ 申请额（`:77-79`）
   - **CAS 状态闸门**：`UPDATE ... WHERE id=? AND apply_status='APPLY'`（`:85-93`），防重复审核
   - 发 MQ（`:96-103`）
3. **打款**：`MemberWalletExecute.memberWithdrawal()`（`manager-api/src/main/java/cn/lili/event/impl/MemberWalletExecute.java:47-82`）
   - `VIA_AUDITING` → 二次状态校验（`:56-60`）→ `memberWalletService.withdrawal(id)`
   - `withdrawal()`（`MemberWalletServiceImpl.java:322-369`）：按 `WithdrawalSetting.type` 选渠道（`WECHAT` / 支付宝），`cashierSupport.transfer(...)`（`:336-338`）
     - 微信：置 `WAIT_USER_CONFIRM` + `outBillNo` + `wechatPackage`（`:345-348`）
     - 支付宝：直接 `SUCCESS`（`:350`）
     - 失败：`ERROR` + `errorMessage`（`:352-355`）
4. **终态**：`SUCCESS` → MQ → `reduceFrozen()` 扣冻结（`MemberWalletExecute.java:63-68`）；`ERROR` / `FAIL_AUDITING` → `increaseWithdrawal()` 冻结退回可用余额（`:69-78`、`MemberWalletServiceImpl.java:106-118`）
5. **用户确认收款**：`MemberWithdrawApplyServiceImpl.transferSuccess(outBillNo)`（`:146-170`）`WAIT_USER_CONFIRM → SUCCESS`

### 3.4 入口

| 端 | 文件 | 说明 |
|---|---|---|
| 买家申请 | `buyer-api/src/main/java/cn/lili/controller/wallet/MemberWithdrawApplyBuyerController.java` | 提现申请 / 查记录 |
| 买家钱包 | `buyer-api/src/main/java/cn/lili/controller/wallet/MemberWalletBuyerController.java` | 余额、密码 |
| **平台审核** | `manager-api/src/main/java/cn/lili/controller/manager/wallet/MemberWithdrawApplyManagerController.java:39`（`GET /manager/wallet/withdrawApply`）、`:53`（`POST /manager/wallet/withdrawApply` → `audit`） | 只有列表 + 审核；**没有"查打款详情/重试打款/导出"接口** |
| 平台钱包流水 | `manager-api/src/main/java/cn/lili/controller/manager/wallet/WalletLogManagerController.java` | 会员余额流水 |
| 配置 | `system/entity/dto/WithdrawalSetting.java`：`minPrice:20`、`fee:24`（手续费，**代码中未使用**）、`type:28`、`apply:32`、`wechatAppId:37` | `SettingEnum.WITHDRAWAL_SETTING`（`framework/src/main/java/cn/lili/modules/system/entity/enums/SettingEnum.java:13`） |

### 3.5 提现域缺陷

1. `WithdrawalSetting.fee`（手续费）字段存在但**没有任何扣费代码**（全库仅在实体定义处出现）。
2. 打款渠道只有微信商家转账与支付宝转账两种；无银行卡代付。
3. 微信 `WAIT_USER_CONFIRM` 依赖用户点击收款，超时无补偿任务（`TimedTask` 无对应 handler）。
4. 平台审核页无"打款凭证/失败原因"展示接口（`errorMessage` 未在 controller 输出）。
5. **B 端提现（商户货款提现）完全空白**：账单 `complete()` 后没有任何资金动作，与钱包体系零耦合。

---

## 4 平台佣金

### 4.1 费率配置位置：商品末级分类（不是店铺级、不是全局）

链路：

```
Category.commissionRate  (Double, 百分比数值)
  framework/src/main/java/cn/lili/modules/goods/entity/dos/Category.java:52
        ↓
CommissionRender.buildCartPrice()   framework/src/main/java/cn/lili/modules/order/cart/render/impl/CommissionRender.java:56
  - step() = RenderStepEnums.PLATFORM_COMMISSION   :43
  - 取 categoryPath 最后一段 categoryId            :67-68
  - commissionRate = categoryService.getCategoryById(categoryId).getCommissionRate()   :70
  - priceDetailDTO.setPlatFormCommissionPoint(commissionRate)                           :71
  - 积分/砍价订单在此额外写 settlementPrice                                             :75-90
        ↓
PriceDetailDTO.recount()  platFormCommission = settlementBase * point / 100
  framework/src/main/java/cn/lili/modules/order/order/entity/dto/PriceDetailDTO.java:210-212
  （计费基数 commissionSettlementBase()：:185-191，有礼品卡 = flowPrice + giftCardPrice）
        ↓
StoreFlow.commissionPrice ← priceDetail.platFormCommission
  framework/src/main/java/cn/lili/modules/order/order/entity/dos/StoreFlow.java:129, :215
        ↓
Bill.commissionPrice ← SUM(li_store_flow.commission_price) WHERE flow_type='PAY'
  framework/src/main/java/cn/lili/modules/store/serviceimpl/BillServiceImpl.java:88, :132-137
```

### 4.2 结论与风险

- **费率是"分类级"单一维度**：没有 `店铺 × 分类`、没有 `店铺 × 商品`、没有平台全局默认费率兜底。`SettingEnum`（`SettingEnum.java:9-74`）里**不存在任何佣金/结算相关配置项**（只有 `WITHDRAWAL_SETTING:13`、`ORDER_SETTING:35`、`POINT_SETTING:43`、支付三项 `:61-67` 等）。
- 分类 `commissionRate` 为 `null` 时：`PriceDetailDTO.recount():210` 做了 null 判断 → 佣金 0（"免佣"效果），但**没有任何默认值兜底或告警**。
- 只有"末级分类"生效：`CommissionRender.java:67-68` 取 `categoryPath` 最后一段，二级/一级分类上配的费率不会生效，运营配错即静默 0 佣金。
- 费率**不落快照**：`StoreFlow` 只存 `commissionPrice` 金额，不存 `commissionRate` 与 `categoryId` 的费率值。所以"按历史费率复核"做不了，只能核金额。
- 积分/砍价订单：`billPrice` 直接取 `settlementPrice`（`PriceDetailDTO.java:215-216`），但 `platFormCommission` 仍按 `settlementBase` 计算（`:210-212`），存在**对平台补贴部分重复抽佣**的口径疑问，需业务确认（`CommissionRender.java:75-90` 的 `settlementPrice` 写法未见与佣金互斥）。

---

## 5 支付（payment）与退款回滚

### 5.1 结构现状：没有 PaymentLog 表、没有 PaymentChannel 实体

- `PaymentLog` **不是表**，是 `li_order` 的只读投影 VO：
  - 类：`framework/src/main/java/cn/lili/modules/order/order/entity/vo/PaymentLog.java:23`（字段 `sn:28`、`tradeSn:31`、`storeId:34`、`storeName:37`、`payStatus:49`、`receivableNo:52`、`paymentMethod:55`、`paymentTime:59`、`flowPrice:63`、`payOrderNo:66`）
  - SQL：`@Select("select * from li_order ...")`，`framework/src/main/java/cn/lili/modules/order/order/mapper/OrderMapper.java:76-77`
- **全库无 `PaymentChannel` 类**。支付渠道 = 枚举 + 配置 + 插件：
  - 渠道枚举：`framework/src/main/java/cn/lili/modules/payment/entity/enums/PaymentMethodEnum.java`（WECHAT / ALIPAY / UNIONPAY / WALLET / BANK_TRANSFER 等）
  - 渠道配置（Setting 表 `li_setting`，按 `SettingEnum` 名存 JSON）：`PAYMENT_SUPPORT:61`、`ALIPAY_PAYMENT:63`、`WECHAT_PAYMENT:65`、`UNIONPAY_PAYMENT:67`（`SettingEnum.java`）
  - 插件实现：`framework/src/main/java/cn/lili/modules/payment/kit/plugin/{wechat,alipay,unionpay,wallet,bank}/`
- 退款单：`framework/src/main/java/cn/lili/modules/payment/entity/RefundLog.java`（`@TableName("li_refund_log")`）：`afterSaleNo:35`、`orderSn:38`、`totalAmount:41`、`payPrice:44`、`isRefund:47`、`paymentName:53`、`paymentReceivableNo:57`、`outOrderNo:60`、`receivableNo:64`、`errorMessage:70`
- 支付单轨迹：**没有独立支付单/交易单表**，`tradeSn` 只是订单上的字段；充值走 `Recharge`（`framework/src/main/java/cn/lili/modules/wallet/entity/dos/Recharge.java`）。

### 5.2 退款入口（重构分账逻辑的挂钩点）

统一入口：`framework/src/main/java/cn/lili/modules/payment/kit/RefundSupport.java:46-73`

```java
public void refund(AfterSale afterSale) {
    Order order = orderService.getBySn(afterSale.getOrderSn());                      // :47
    BigDecimal channelRefund = giftCardCashService.resolveChannelRefundAfterGiftCardForAfterSale(afterSale); // :48
    if (channelRefundAmount <= 0D) { storeFlowService.refundOrder(afterSale); return; }  // :50-54 全额回卡，不调三方
    RefundLog refundLog = RefundLog.builder()...                                      // :55-66
    Payment payment = (Payment) SpringContextUtil.getBean(paymentMethodEnum.getPlugin()); // :68
    payment.refund(refundLog);                                                        // :69 三方退款
    storeFlowService.refundOrder(afterSale);                                          // :72 流水回滚
}
```

三个业务触发点（`framework/src/main/java/cn/lili/modules/order/aftersale/serviceimpl/AfterSaleServiceImpl.java`）：
- `:284` 商家审核通过 + 售后类型=退款 + 退款方式=原路退回 → 直接退
- `:371` 商家收货确认 + 原路退回 → 退
- `:403` 平台仲裁退款 `refund()`

### 5.3 "按店铺回滚"实际发生在哪里

`StoreFlowServiceImpl.refundOrder(afterSale)`（`:137-255`）—— **这是二次开发重构退款分账的唯一正确入口**：

1. `flowType=REFUND`，回填 `refundSn/orderSn/orderItemSn/storeId/...`（`:140-153`）
2. 按 `orderItemSn + PAY` 取原流水（`:158-159`）
3. **按数量分摊**：`commissionPrice = 原佣金 / 原数量 * 退款数量`（`:165`）；`distributionRebate` 同理（`:167`）；`siteCouponCommission`（`:171`）；`giftCardSubsidyPrice`（`:176-178`）；`settlementBasePrice`（`:179-181`）
4. **退款结算额**：`billPrice = actualRefundPrice + siteCouponCommission - commissionPrice - distributionRebate`（`:188-195`，注释在 `:183-186`）
5. **全退判定**：`storeFlow.billPrice == payStoreFlow.finalPrice`（`:209-210`）→ 原 PAY 流水 `fullRefund=true`、分账 JSON 全置 0、`billTime=now`、`profitSharingStatus=ORDER_CANCEL`（`:211-220`）
6. **部分退**：按 `proportion = (原数量 - 累计退款数量) / 原数量` 重算分账并回写 PAY 流水的 `profitSharing` JSON（`:221-252`）

多店铺拆分：`StoreFlow` 本身按 `orderItemSn`（item 级）建，`storeId` 来自 item；一个订单跨店铺时天然拆成多条流水，账单按 `storeId` 聚合 → 按店铺回滚在数据模型上是成立的。

### 5.4 退款/分账的确定性缺陷

| 级别 | 缺陷 | 证据 |
|---|---|---|
| **P0** | **部分退款不写 `billTime`**：`storeFlow.setBillTime(...)` 只在全退两个分支（`:220`、`:237`），`else` 分支（`:238-248`）没有；而账单退款聚合依赖 `bill_time BETWEEN`（`BillSearchParams.java:68`）→ `bill_time IS NULL` 的 REFUND 流水**永不进账单**，商家按全额 PAY 结算，平台多付钱 | `StoreFlowServiceImpl.java:238-254` + `StoreFlowMapper.java:95-103` |
| P0 | 部分退款不改原 PAY 流水的 `finalPrice/billPrice`，只改 `profitSharing` JSON；账单仍按原金额入账，抵扣完全依赖 REFUND 流水（叠加上条 → 双重漏算） | `StoreFlowServiceImpl.java:250-252` |
| P1 | `profitSharingStatus` 与 `billTime` 混用：解冻任务把 `bill_time` 改成 NOW()（`StoreFlowMapper.java:43`），冲掉了 `+180 天` 的设计（`StoreFlow.java:235-237`） | 见 §1.4 |
| P1 | 已出账账单不感知后续退款：退款只影响"下一张账单"，`Bill` 无"期后调整"字段/机制（`Bill.java` 无 adjust 类字段） | `Bill.java:82-135` |
| P1 | `refundOrder` 无幂等键（`refundSn` 无唯一约束校验），MQ 重投会产生重复 REFUND 流水 | `StoreFlowServiceImpl.java:141-142` |
| P2 | `RefundLog.paymentReceivableNo` 取 `order.getReceivableNo()`（`RefundSupport.java:62`），跨店铺订单只有一个订单级三方流水号，分店铺退款对账时无法定位 | 同左 |
| P2 | 退款失败（`isRefund=false` 的 RefundLog）没有补偿任务重试；`ERROR` 只落库 | `RefundLog.java:47,70` |

---

## 6 结算链路完整性核对（对照 README）

`README.md:132-159` 的升级计划把 5 项标为 🔜 规划中；代码事实：

| README 项 | 代码是否存在 | 入口 | 实现 |
|---|---|---|---|
| 🔜 店铺结算汇总（`README.md:153`） | **已实现** | `GET /manager/finance/report/store-settlement`（`FinanceManagerController.java:86`） | `FinanceReportServiceImpl.storeSettlementSummary()`（`FinanceReportServiceImpl.java:42-45`）→ `FinanceReportMapper.storeSettlementSummary()`（`FinanceReportMapper.java:67-100`）：流水聚合 + `li_bill` 各状态金额子查询 |
| 🔜 支付方式汇总（`README.md:154`） | **已实现** | `GET /manager/finance/report/payment-method`（`:98`） | `FinanceReportMapper.paymentMethodSummary()`（`:103-119`） |
| 🔜 结算台账（`README.md:155`） | **已实现** | `GET /manager/finance/report/settlement-ledger`（`:110`） | `FinanceReportMapper.settlementLedger()`（`:126-142`）：`pendingFlowAmount`(WAIT_COMPLETE 流水) + `outUnpaidAmount`/`checkUnpaidAmount`/`paidAmount` |
| 🔜 钱包流水（`README.md:156`） | **部分实现**：只有**导出**，无列表接口 | `GET /manager/finance/wallet-log/export`（`:52`） | `FinanceExportServiceImpl.exportWalletLog()`（`FinanceExportServiceImpl.java:217-230`）；列表仍走 `WalletLogManagerController` |
| 🔜 财务汇总（`README.md:157`） | **已实现** | `GET /manager/finance/report/platform`（`:74`）、商家端 `GET /store/finance/report/store-summary`（`FinanceStoreController.java:54`） | `FinanceReportMapper.platformPeriodReport()`（`:27-61`）、`storePeriodSummary()`（`:147-168`） |
| 结算单导出/批量下载 | **已实现** | `GET /manager/finance/bill-list/export`（`:62`）、`POST /manager/finance/bill/batchDownload`（`:68`） | `FinanceExportServiceImpl.java:83-150` |
| 店铺流水导出 | **已实现** | `GET /store/finance/store-flow/export`（`FinanceStoreController.java:40`） | `FinanceExportServiceImpl.java:248-...` |

**结论：README 与代码不同步——报表层（`cn.lili.modules.finance`）是已完成的二开成果，不是"规划中"。**

但报表与账单**口径不一致**（这是二开必须修的问题）：

| 维度 | 账单（Bill） | 报表（FinanceReport） |
|---|---|---|
| 时间字段 | `li_store_flow.bill_time`（`BillSearchParams.java:68`） | `li_store_flow.create_time`（`FinanceReportMapper.java:52-53,92-93,111-112`） |
| 账单状态金额 | 本账单一行 | 子查询里按 `li_bill.create_time`（出账时间）过滤（`:82-90`）——与流水的 `create_time` 是**两条时间轴** |
| 佣金 | `SUM(commission_price) PAY − REFUND`（`StoreFlowMapper.java:112-121`） | 同口径（`FinanceReportMapper.java:72-73`） |
| 待结算 | 不含"待结算"概念（出账即锁定） | `pendingFlowAmount = SUM(bill_price) WHERE profit_sharing_status='WAIT_COMPLETE'`（`:129-130`） |

结果：同一店铺同一周期，"报表应结"与"账单 billPrice"数字必然不等（因为一个按流水创建时间、一个按可结算时间）。财务对账时会直接暴露。

---

## 7 二次开发改动点清单

### P0（不修就是资金错误）

| # | 改动 | 落地位置 | 验收 |
|---|---|---|---|
| 1 | 部分退款补写 `billTime`：`else` 分支（`:238-248`）末尾加 `storeFlow.setBillTime(new Date())`，并在 `payStoreFlow` 上按 `proportion` 回写 `billPrice/finalPrice/commissionPrice` | `framework/src/main/java/cn/lili/modules/order/order/serviceimpl/StoreFlowServiceImpl.java:238-254` | 造"部分退款→下张账单"用例，账单 `refundPrice` 不为 0 |
| 2 | 拆分 `bill_time` 双语义：新增 `settle_ready_time`（可结算时间）与 `profit_shared_time`（分账时间），账单过滤改 `settle_ready_time`，解冻任务只写 `profit_shared_time` | `StoreFlow.java:163`、`StoreFlowMapper.java:41-59`、`BillSearchParams.java:68`、`StoreFlowServiceImpl.java:348-355` | `+180 天` 规则生效，不受分账任务影响 |
| 3 | 出账幂等：`createBill` 前按 `storeId + startTime + endTime + billStatus<>'CANCEL'` 查重；`createBill` + `updateSettlementDay` 放同一事务；给 `li_bill(store_id,start_time,end_time)` 建唯一索引 | `BillServiceImpl.java:62-91`、`OrderEveryDayTaskExecute.java:309-327` | 重复触发任务只产生一张账单 |
| 4 | 账单状态机补 `REFUSE` / `CANCEL`，`check()`/`complete()` 改 CAS 更新，记录操作人 | `BillStatusEnum.java:14-22`、`BillServiceImpl.java:199-231` | 并发点两次只成功一次 |
| 5 | 报表口径对齐：`FinanceReportMapper` 全部聚合从 `create_time` 改为账单口径（`bill_time` 或账单表），或明确标注"业务发生口径"并在前端提示 | `framework/src/main/java/cn/lili/modules/finance/mapper/FinanceReportMapper.java:52-53,82-90,92-93,111-112` | 同期报表应结 == 账单 billPrice 合计 |
| 6 | 修 `initBillPrice` NPE | `BillServiceImpl.java:156` | 空流水店铺不抛异常、出 0 元账单或不建账单 |

### P1（结算闭环必需）

| # | 改动 | 落地位置 |
|---|---|---|
| 7 | 新增结算打款实体 `li_store_settlement_pay`（billId、金额、收款账户快照、渠道、状态、三方流水号、回单、操作人、时间），`complete()` 改为"发起打款"，打款回调再置 COMPLETE | 新建 `modules/store/entity/dos/SettlementPay.java`、`BillServiceImpl.java:216-231` |
| 8 | 新增店铺资金账户 `li_store_wallet`（可用/冻结/待结算）+ `li_store_wallet_log`，账单 COMPLETE 时入账，支持商户提现 | 新建 `modules/wallet/entity/dos/StoreWallet.java` + `StoreWalletServiceImpl`，参考 `MemberWalletServiceImpl.java:104-182` 的原子 SQL |
| 9 | 商户提现：复用 `WithdrawStatusEnum` 状态机 + `CashierSupport.transfer`，平台审核入口仿 `MemberWithdrawApplyManagerController.java:39-55` | 新建 `StoreWithdrawApply` + controller |
| 10 | 实现 `immediatelyBill()`（当前空实现）：支持平台对单店铺即时结算，区间取 `[settlement_day, now]` | `BillServiceImpl.java:171-190` |
| 11 | 账单期后调整：给 `Bill` 加 `adjustPrice / adjustReason / adjustBillId`，退款命中已出账账单时生成调整单，下一期冲抵 | `Bill.java`、`StoreFlowServiceImpl.refundOrder()` 末尾 |
| 12 | 佣金费率兜底与快照：`Category.commissionRate` 为空时取平台默认（新增 `SettingEnum.PLATFORM_COMMISSION_SETTING`）；`StoreFlow` 增加 `commissionRate` 快照字段 | `CommissionRender.java:70-71`、`StoreFlow.java:129`、`SettingEnum.java` |
| 13 | `withdrawalSetting.fee` 落地扣费（当前字段存在但全库无使用） | `MemberWalletServiceImpl.applyWithdrawal():265-319`、`WithdrawalSetting.java:24` |
| 14 | 微信 `WAIT_USER_CONFIRM` 超时补偿任务 + 打款失败重试 | 新增 `EveryHourExecute` 实现，参考 `manager-api/src/main/java/cn/lili/timetask/handler/impl/order/` |

### P2（可维护性 / 审计）

| # | 改动 | 落地位置 |
|---|---|---|
| 15 | 删除死代码 `BillDTO`，或补 `commissionRate/categoryId` 后启用 | `framework/src/main/java/cn/lili/modules/store/entity/dto/BillDTO.java` |
| 16 | 修正 `Bill.java:55`、`BillListVO.java:40` 的错误枚举注释 | 同左 |
| 17 | `settlement_cycle` 为空/格式非法时启动期校验或后台告警（否则永不出账） | `StoreDetail.java:142`、`StoreDetailMapper.java:70-75` |
| 18 | 结算单/流水导出补"费率、计费基数"列，便于商家对账 | `FinanceExportServiceImpl.java:303-364`（`writeBillContent` / `writePayFlowSheet`） |
| 19 | 管理端补"账单列表 + 待结算金额 + 一键出账（按店铺）"接口 | `BillManagerController.java` 新增；`BillService` 新增 `createBill(storeId, start, end)` 显式入参版 |
| 20 | 统一支付观测：新增 `li_payment_log` 落每次支付/退款请求响应（当前只有 `li_order.receivable_no` 与 `li_refund_log`） | 新建表 + `RefundSupport.java:55-72` 与 `OrderCashier.java:98` 埋点 |

---

## 8 附：关键枚举与常量速查

| 名称 | 值 | 位置 |
|---|---|---|
| `BillStatusEnum` | OUT / CHECK / COMPLETE | `framework/src/main/java/cn/lili/modules/store/entity/enums/BillStatusEnum.java:14,18,22` |
| `FlowTypeEnum` | PAY / REFUND | `framework/src/main/java/cn/lili/modules/order/order/entity/enums/FlowTypeEnum.java` |
| `WithdrawStatusEnum` | APPLY / VIA_AUDITING / D_VIA_AUDITING / FAIL_AUDITING / D_FAIL_AUDITING / WAIT_USER_CONFIRM / SUCCESS / ERROR | `framework/src/main/java/cn/lili/modules/wallet/entity/enums/WithdrawStatusEnum.java:13-44` |
| `ProfitSharingStatusEnum` | WAIT_COMPLETE / PROCESSING / ORDER_CANCEL … | `framework/src/main/java/cn/lili/modules/order/order/entity/enums/ProfitSharingStatusEnum.java` |
| 出账每日任务 cron | `0 0 0 * * ?`（可配 `lili.schedule.every-day-cron`） | `manager-api/src/main/java/cn/lili/timetask/config/TimedTaskScheduler.java:33` |
| 手动触发任务 ID | `ORDER_CREATE_BILL` / `ORDER_PROFIT_SHARING` / `ORDER_CLOSE_AFTER_SALE` / `ORDER_CLOSE_COMPLAINT` / `ORDER_AUTO_COMPLETE` / `ORDER_AUTO_EVALUATE` | `manager-api/src/main/java/cn/lili/controller/manager/setting/TimedTaskManagerController.java:104-109` |
| 账单号前缀 | `B` | `BillServiceImpl.java:86` |
| 流水号前缀 | `SF` | `StoreFlowServiceImpl.java:141` |
| 提现单号前缀 | `W` | `MemberWalletServiceImpl.java:301` |
| 支付流水默认结算延迟 | 180 天 | `StoreFlow.java:235-237` |
