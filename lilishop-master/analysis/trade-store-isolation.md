# lilishop 交易链路多商户隔离分析报告（商品 / 购物车 / 订单 / 售后 / 促销）

- 项目：lilishop 4.3（Spring Boot 4 + MyBatis-Plus，B2B2C 多商户），根目录 `lilishop-master/`
- 分析方式：纯静态阅读，未修改任何源码
- **下文所有路径均相对项目根 `lilishop-master/`**，格式 `文件:行号`
- 结论强度：`已证实`（直接读到代码）/ `推断`（由字段与调用链推导，已标注）

---

## 0. 结论速览

| 问题 | 结论 | 关键证据 |
|---|---|---|
| 商品是否带 storeId | 带。`Goods` 与 `GoodsSku` 双写 storeId/storeName，SKU 从 Goods 复制 | `framework/src/main/java/cn/lili/modules/goods/entity/dos/Goods.java:104`、`.../GoodsSku.java:123,219` |
| 商品审核 | **平台审核**（店铺只能申请/下架上架，不能自审）；是否强制审核由平台配置 `goodsCheck` 决定 | `GoodsServiceImpl.java:777,384`、`GoodsManagerController.java:101`、`GoodsStoreController.java:52-163` |
| 购物车是否带 storeId | 带，且**购物车不落库**，整份 `TradeDTO` 存 Redis | `CartBase.java:21`、`CartServiceImpl.java:242,252` |
| 拆单在哪一步完成 | **渲染阶段按 storeId 分组**生成 `CartVO`，**下单阶段 1 个 CartVO = 1 张 Order**，两段式 | `CheckDataRender.java:178`、`OrderServiceImpl.java:219-222` |
| Order/OrderItem 的 storeId 归属 | `Order` 有 storeId/storeName；`OrderItem` **没有** storeId，店铺归属只能 `orderSn → Order.storeId` 推导 | `Order.java:53,56`、`OrderItem.java`（全字段无 storeId） |
| 金额如何分摊 | 每个店铺一个独立 `PriceDetailDTO`，从 SKU 明细累加到店铺购物车，再累加到父单 Trade；订单金额、佣金、结算价全部是**店铺级**字段 | `CartPriceRender.java:47-48,62-65,80-83`、`StoreFlow.java:211-217` |
| 促销是平台级还是店铺级 | 券/满减/拼团/限时折扣/积分商品 = **店铺级**（继承 `BasePromotions.storeId`，店铺自建自审）；**秒杀 = 平台级活动 + 店铺申请**（申请即通过，平台事后只能删） | `BasePromotions.java:30`、`Seckill.java:64-65`、`SeckillApplyServiceImpl.java:161-213` |
| 店铺只看到自己数据靠什么 | 三层：查询条件（`OrderSearchParams`）、单对象鉴权（`OperationalJudgment`）、写操作 wrapper（`getUpdateWrapperByStoreAuthority`） | `OrderSearchParams.java:152`、`OperationalJudgment.java:45-50`、`GoodsServiceImpl.java:813-818` |

**一句话架构**：父单 `li_trade`（无店铺）→ N 个子单 `li_order`（一店一单，带 storeId）→ M 个 `li_order_item`（无 storeId）→ N 条 `li_store_flow`（按店铺记账）。隔离边界画在 `li_order` 这一层，`li_order_item` 之下靠继承。

---

## 1. 商品域：`framework/src/main/java/cn/lili/modules/goods`

### 1.1 Goods / GoodsSku 都带 storeId

- `.../goods/entity/dos/Goods.java:104` `private String storeId;`、`:107` `private String storeName;`、`:116` `private String authFlag;`、`:73` `private Boolean marketEnable;`
- `.../goods/entity/dos/GoodsSku.java:123` storeId、`:126` storeName、`:135` authFlag、`:75` marketEnable
- SKU 侧店铺信息来自 Goods 复制，不是独立维护：`GoodsSku.java:219` `this.storeId = goods.getStoreId();`（构造器，含 `:220` storeName）
- 结论：商品域是**双表冗余店铺标识**（Goods + GoodsSku 各存一份）。冗余带来一个二开风险：改店铺归属必须两张表一起改，代码里没有集中入口（`GoodsServiceImpl.java:784` 只在新增时写一次 `goods.setStoreId(storeDetail.getId());`）。

### 1.2 上下架与审核：平台审核，店铺只能上下架

审核（`authFlag`）三条路径：

1. 新增商品时由**平台配置决定初始审核状态**：`GoodsServiceImpl.java:777`
   `goods.setAuthFlag(Boolean.TRUE.equals(goodsSetting.getGoodsCheck()) ? GoodsAuthEnum.TOBEAUDITED.name() : GoodsAuthEnum.PASS.name());`
   → 平台设置 `goodsCheck=false` 时店铺商品直接 PASS 上架，`goodsCheck=true` 时必须平台审核。
2. 审核动作只存在于平台端：`GoodsServiceImpl.java:384` `public boolean auditGoods(List<String> goodsIds, GoodsAuthEnum goodsAuthEnum)`，`:389` `goods.setAuthFlag(goodsAuthEnum.name());`、`:391` `goodsSkuService.updateGoodsSkuStatus(goods);`（审核结果同步到 SKU）
3. 平台控制器 `manager-api/src/main/java/cn/lili/controller/manager/goods/GoodsManagerController.java:101` `goodsService.auditGoods(goodsIds, GoodsAuthEnum.valueOf(authFlag))`

店铺端 `manager-api/src/main/java/cn/lili/controller/seller/goods/GoodsStoreController.java`：`@RequestMapping("/store/goods/goods")`（`:52`），只有 `:155` 下架 `updateGoodsMarketAble(goodsId, GoodsStatusEnum.DOWN, "商家下架")`、`:163` 上架 `UPPER`、`:72/:81/:90/:99/:242` 各查询接口强制 `goodsSearchParams.setStoreId(storeId)`。**店铺端没有任何 audit 接口** → 店铺自审能力为 0，`GoodsAuthEnum` 仅 `TOBEAUDITED/PASS/REFUSE`。

上下架实现分三条（按调用者区分权限）：

- 店铺版：`GoodsServiceImpl.java:406` `public Boolean updateGoodsMarketAble(List<String> goodsIds, GoodsStatusEnum goodsStatusEnum, String underReason)`，`:414` 取 `this.getUpdateWrapperByStoreAuthority()`，`:415-416` 写 `marketEnable`/`underMessage`，`:424` `updateWrapper.in(Goods::getId, goodsIds);`，`:427` 同步 `updateGoodsStatus`
- 平台版：`GoodsServiceImpl.java:466` `managerUpdateGoodsMarketAble(...)`，`:475` `this.checkManagerAuthority();`，`:477` `new LambdaUpdateWrapper<>()`（**不加 storeId 条件**，可批量操作全平台商品）
- 按店铺批量（关店/清退场景）：`GoodsServiceImpl.java:441` `updateGoodsMarketAbleByStoreId(String storeId, ...)`，`:454` `updateWrapper.eq(Goods::getStoreId, storeId);`，`:458` `updateGoodsSkuStatusByStoreId(storeId, ...)`
- `underStoreGoods`：`GoodsServiceImpl.java:161` `public void underStoreGoods(String storeId)`，内部转调 `updateGoodsMarketAbleByStoreId(storeId, DOWN, "店铺关闭")`（同一实现，属店铺关闭时的级联下架）

权限包装器（商品域防越权的核心）：

- `GoodsServiceImpl.java:813` `private LambdaUpdateWrapper<Goods> getUpdateWrapperByStoreAuthority()`，`:816-818` `if (authUser != null) { updateWrapper.eq(Goods::getStoreId, authUser.getStoreId()); }`
- `GoodsServiceImpl.java:828` `checkStoreAuthority()`，`:831` `role().equals(UserEnums.STORE) && getStoreId() != null`
- `GoodsServiceImpl.java:842` `checkManagerAuthority()`，`:845` 非 MANAGER 抛 `USER_AUTHORITY_ERROR`
- 同文件另有 `getQueryWrapperByStoreAuthority()` 做查询侧同等限制

> 设计评价：`authUser != null` 才加条件，意味着**非店铺角色（含买家 token 误入）时不加 storeId 限制**，安全性依赖 controller 层已限定 `/store/**` 路由。二开若把 `updateGoodsMarketAble` 暴露到 buyer 端会直接变成越权批量改商品。

---

## 2. 购物车：`framework/src/main/java/cn/lili/modules/order/cart`

### 2.1 购物车不落库（Redis only）

- `.../cart/service/CartServiceImpl.java:237` `private String getOriginKey(CartTypeEnum cartTypeEnum)`，`:242` `return cartTypeEnum.getPrefix() + currentUser.getId();` —— **key 只按会员 ID，不含店铺**
- `CartServiceImpl.java:248` `readDTO`，`:252` `tradeDTO = (TradeDTO) cache.get(cacheKey);`，`:263-267` 无数据时 `new TradeDTO(checkedWay)` + `setMemberId/setMemberName`
- 结论：购物车是「一个买家一份大 TradeDTO」，内部用店铺字段做逻辑分组；**没有 li_cart 表**，所以不存在「购物车表按店铺隔离」的问题，隔离发生在内存分组。

### 2.2 三层 VO：CartBase → CartSkuVO → CartVO

- `.../cart/entity/vo/CartBase.java:21` `private String storeId;`、`:24` `storeName`
- `CartSkuVO.java:105` 构造器 `CartSkuVO(GoodsSku)`，`:118-119` `this.setStoreId(goodsSku.getStoreId()); this.setStoreName(goodsSku.getStoreName());`；`:125` 第二构造器（带 promotionMap）、`:140-141` `rebuildBySku` 同样复制 → SKU 行的店铺来自商品
- `CartVO.java:32` `private List<CartSkuVO> skuList;`、`:82` `public CartVO(CartSkuVO cartSkuVO)` —— **CartVO 就是一个店铺的购物车**，店铺字段由第一个 SKU 带入

### 2.3 渲染管线：店铺分组发生在 CHECK_DATA 这一步

入口 `.../cart/render/TradeBuilder.java:56` `buildCart` → `:67` `renderCartBySteps(tradeDTO, RenderStepStatement.cartRender)`；`:74` `buildChecked`；`:100` `public Trade createTrade(TradeDTO tradeDTO)` → `:114` `return tradeService.createTrade(tradeDTO);`（`:106/:108/:110` 按单店/拼团/普通走不同 render）。步骤链表见 `.../cart/entity/enums/RenderStepEnums.java`：CHECK_DATA → CHECKED_FILTER → COUPON → SKU_PROMOTION → FULL_DISCOUNT → NTH_ITEM_DISCOUNT → GIFT_CARD → SKU_FREIGHT → DISTRIBUTION → PLATFORM_COMMISSION → CART_PRICE → CART_SN。

**分组核心 `.../cart/render/impl/CheckDataRender.java`：**

- `:178` `Map<String, List<CartSkuVO>> storeCollect = tradeDTO.getSkuList().stream().collect(Collectors.groupingBy(CartSkuVO::getStoreId));`
- `:181` `CartVO cartVO = new CartVO(storeCart.getValue().get(0));`
- `:187` `cartVO.setDeliveryMethod(...)`（`:184` 用 `eCouponStore` 判定店铺发货方式）
- `:196-198` 店铺可领券过滤 `coupon.getStoreId().equals(storeCart.getKey())`
- `:209` `tradeDTO.setCartList(cartList);`

**勾选过滤 `CheckedFilterRender.java`：** `:31` 只保留 `Boolean.TRUE.equals(i.getChecked())` 的 SKU，`:39` `cartVO.setSkuList(cartVO.getCheckedSkuList())` —— 店铺级「全选」通过 `CartVO.checked` 表达，空店铺购物车不会被移除（`:35-41` 无条件 `cartVOList.add`），下游靠 `checkedSkuList` 判空。

**金额按店铺汇总 `CartPriceRender.java`：** `:47-48` 每个 CartVO `new PriceDetailDTO()`；`:62-65` 按 checked SKU 明细做 `accumulationPriceDTO`；`:80-83` 再把店铺金额汇总到 trade 级 `PriceDetailDTO`。→ **金额从 SKU 明细 → 店铺 → 父单三级累加，天然按店铺分摊，不存在"事后按比例拆"的算法。**

**促销按店铺过滤 `CouponRender.java`：** `:147` 店铺券匹配 `cartSkuVO.getStoreId().equals(memberCoupon.getStoreId())`；`:282-283` 平台券/店铺券分发；`:285` 平台券且 `storeCommission > 0` 时计算店铺承担额；`:294`/`:327` `setSiteCouponPoint(coupon.getStoreCommission())`。

---

## 3. 订单域：`framework/src/main/java/cn/lili/modules/order/order`

### 3.1 拆单：CartVO（店铺）→ Order，一次循环完成

`.../order/serviceimpl/OrderServiceImpl.java`：

- `:207` `public void intoDB(TradeDTO tradeDTO)`（`@Transactional`）
- `:219` `tradeDTO.getCartList().forEach(item -> {` —— **遍历的粒度就是店铺**
- `:222` `Order order = new Order(item, tradeDTO);` —— **一个 CartVO 生成一张 li_order**
- `:232` `item.getCheckedSkuList().forEach(`，`:234` `orderItems.add(new OrderItem(sku, item, tradeDTO));`
- `:247` `this.saveBatch(orders);`、`:249` `orderItemService.saveBatch(orderItems);`、`:251` `orderLogService.saveBatch(orderLogs);`
- `:253` `appointmentService.stashCheckoutForPayment(tradeDTO);`

上游 `.../order/serviceimpl/TradeServiceImpl.java`：`:105` `createTrade` → `:108` `new Trade(tradeDTO)` → `:115` `save` → `:117` `orderService.intoDB(tradeDTO);` → `:121` 缓存 → `:122` 发 MQ `ORDER_CREATE`；校验 `:137-156`，其中 `:140` `noneMatch(CartVO::getChecked)` 抛 `ORDER_NOT_EXIST_VALID`。

**拆单方式总结（已证实）**：不是"下单时按店铺拆分"，而是"**购物车渲染阶段已按 storeId 分组成 cartList，下单阶段 1:1 落库**"。父单 `Trade` 在 `.../order/entity/dos/Trade.java:23` `@TableName("li_trade")`，只有 `:31` `sn`，**无 storeId**。

### 3.2 Order 字段与金额

`.../order/entity/dos/Order.java`（`@TableName("li_order")`）：

| 行 | 字段 | 说明 |
|---|---|---|
| `:47` | `sn` | 子单号 |
| `:50` | `tradeSn` | 父单号（一次支付对应 N 个子单） |
| `:53` | `storeId` | **店铺隔离主键** |
| `:56` | `storeName` | 冗余 |
| `:121` | `flowPrice` | 买家实付 |
| `:124` | `goodsPrice` | 商品总额 |
| `:127` | `freightPrice` | 运费 |
| `:130` | `discountPrice` | 优惠额 |
| `:133` | `updatePrice` | 改价差额 |
| `:180` | `parentOrderSn` | 父单引用 |
| `:213` | `usePlatformMemberCouponId` | 平台券 |
| `:236` | `public Order(CartVO cartVO, TradeDTO tradeDTO)` | 构造器 |

构造器逻辑：`:238-240` 依次 copy `tradeDTO`、`cartVO.getPriceDetailDTO()`、`cartVO`（**storeId 由 CartVO 带入**）；`:246-248` 置 `UNPAID/UNPAID/UNDELIVERED`；`:251` `this.setFreightPrice(cartVO.getPriceDetailDTO().getFreightPrice());`；`:272-282` 平台券写 `usePlatformMemberCouponId`，店铺券写 `useStoreMemberCouponIds`。

`.../order/entity/dos/OrderItem.java`（`@TableName("li_order_item")`）：`:47` orderSn、`:107` afterSaleStatus、`:186` 构造器、`:200` `this.setOrderSn(cartVO.getSn());`、`:211` `this.setSn(SnowFlake.createStr("OI"));`。
**全表无 storeId/storeName** —— 已证实。这是本链路最关键的建模缺口：任何"按店铺统计商品级数据"（店铺维度销量、店铺维度售后率、店铺维度明细对账）都必须 join `li_order`。

`PriceDetailDTO`（`.../order/entity/dto/PriceDetailDTO.java`）：`originalPrice/goodsPrice/freightPrice/discountPrice/couponPrice/giftCardPrice/distributionCommission/platFormCommission/siteCouponPrice/siteCouponPoint/siteCouponCommission/updatePrice/flowPrice/settlementPrice/billPrice`。`recount()` 计算 `flowPrice = (goodsPrice + freightPrice) - (discountPrice + couponPrice + giftCardPrice) [+ updatePrice]`，`platFormCommission = settlementBase * platFormCommissionPoint / 100`，`billPrice = settlementBase - platFormCommission - distributionCommission`。**这套金额全部挂在店铺级对象上**，跨店不存在共享金额。

### 3.3 订单号与状态机

- 父单号：`.../cart/render/impl/CartSnRender.java:29` `tradeDTO.setSn(SnowFlake.createStr("T"))`
- 子单号（每店铺一个）：`CartSnRender.java:39` `item.setSn(SnowFlake.createStr("O"))`
- 订单项号：`OrderItem.java:211` `SnowFlake.createStr("OI")`
- 状态枚举 `.../order/entity/enums/OrderStatusEnum.java:14-25`：`UNPAID, PAID, UNDELIVERED, PARTS_DELIVERED, DELIVERED, COMPLETED, STAY_PICKED_UP, TAKE, CANCELLED`
- 状态是**多个独立位**而非单一状态机：`orderStatus`+`payStatus`+`deliverStatus`（`Order.java:69/75/80`）+ 明细级 `afterSaleStatus`（`OrderItem.java:107`）+ `RefundStatusEnum`（`:406` 处 `RefundStatusEnum.ALL_REFUND`）

### 3.4 三端权限矩阵

操作可行性判定集中在 `.../order/entity/vo/AllowOperation.java`：`:45` editPrice、`:87` cancel、`:102-103` `payStatus==UNPAID && orderStatus==UNPAID → editPrice=true`（**改价仅限未付款未审核前**）、`:112` pay。

| 操作 | 平台端 `manager/order/OrderManagerController` | 商家端 `seller/order/OrderStoreController` | 买家端 `buyer/order/OrderBuyerController` |
|---|---|---|---|
| 路由 | `:39` `/manager/order/order` | `:53` `/store/order/order` | `:41` `/buyer/order/order` |
| 列表 | 全量（可带 storeId 过滤，`OrderSearchParams.java:155-156`） | 强制本店（`OrderSearchParams.java:152` `eq("o.store_id", currentUser.getStoreId())`） | 强制本人（`:159` `eq("o.member_id", ...)`） |
| 详情 | `:78` | `:102`（`OperationalJudgment.judgment(orderService.getBySn(orderSn))`） | `:68` |
| 代客支付 | `:87` | 无 | 无 |
| 改收货人 | `:96` | `:111` | `:81` receiving |
| 改价 | `:108` PUT price | `:121` PUT `/update/{orderSn}/price` | 无 |
| 发货 | 无（平台不发货） | `:133` `/fulfill`、`:143` `/shunfeng/delivery`、`:216` batchDeliver | 无 |
| 取消 | `:125` | `:152` | `:101` |
| 备注 | `:141` sellerRemark | `:259` sellerRemark | 无 |
| 导出 | `:69` | `:203-206` downLoadDeliverExcel（取 `UserContext` 的 storeId）、`:225` queryExportOrder | `:112` 删除订单 |
| 物流 | `:135` getTraces | `:196` getTraces、`:251` getTracesList、`:244` getPackage、`:235` createElectronicsFaceSheet | `:123/:133` |

**权限落地机制（关键）**：仓库里没有按端拆分的 service，三端共用同一套 service，隔离靠 `framework/src/main/java/cn/lili/common/security/OperationalJudgment.java:` `:23-24` 反射取 `memberId`/`storeId` 字段，`:37-38` MANAGER 直通，`:39-43` MEMBER 比 id，`:45-50` STORE 比对 `storeId` 否则抛 `USER_AUTHORITY_ERROR`。落地位置：`OrderServiceImpl.java:387`（cancel）、`:588`（updateConsignee）、`:632`（fulfillOrder）、`OrderPriceServiceImpl.java:94`（改价）。

> 二开风险：`OperationalJudgment` 是反射式鉴权，`Order` 上必须有 `storeId` 字段才生效。若二开新增实体（如新的子单类型）漏了 `storeId`，`STORE` 角色会直接 `USER_AUTHORITY_ERROR` 或（若字段名为空）匹配失败 —— 但**不会静默放行**，属"失败即拒绝"，方向是安全的。

### 3.5 改价是否按店铺

- `.../order/serviceimpl/OrderPriceServiceImpl.java:59` `updatePrice(orderSn, orderPrice)` → `:62` `updateOrderPrice` → `:65` `tradeService.updateTradePrice(order.getTradeSn());`
- `:93` private `updateOrderPrice`：`:94` `OperationalJudgment.judgment(...)`；`:96` 已支付抛 `ORDER_UPDATE_PRICE_ERROR`；`:104` `setUpdatePrice(orderPrice - originalPrice)`；`:108` `setFlowPrice`；`:111` `updateById`；`:114` `updateOrderItemPrice`
- `:129-139` 改价金额按**占比拆分到该订单下的 orderItem**

结论：**改价粒度 = 单张子单 = 单店铺**。平台端与商家端命中同一方法，但**没有 tradeSn 级"一次改多店铺"的接口**；`TradeServiceImpl.java:180` `updateTradePrice(tradeSn)` 只做父单金额重算（`:179-182`），不是批量改价入口。→ 跨店铺统一改价（如平台大促全场改价）在现有代码中没有实现路径，需要新增。

---

## 4. 支付与资金分摊（支撑"金额如何在店铺间分摊"）

- 收银台按父单号取全部子单：`framework/src/main/java/cn/lili/modules/payment/kit/params/impl/TradeCashier.java:67` `orderService.getByTradeSn(payParam.getSn())`（`OrderServiceImpl.java:1050` `getByTradeSn`）
- 支付成功逐店入账：`TradeServiceImpl.java:167` `payTrade(tradeSn)`，`:169-173` 按 tradeSn 查全部 Order 逐个 `payOrder`；`OrderServiceImpl.java:504` `payOrder` → `:516-518` 置 `PAID/PAID` → `:523` `storeFlowService.payOrder(orderSn)`
- 店铺流水：`framework/src/main/java/cn/lili/modules/order/order/entity/dos/StoreFlow.java:37` `@TableName("li_store_flow")`；`:49` orderSn、`:58` storeId、`:138` billPrice；构造器 `:178` `StoreFlow(Order order, OrderItem item, FlowTypeEnum)`，`:189` `setOrderSn(item.getOrderSn())`，`:191-192` `setStoreId(order.getStoreId()); setStoreName(order.getStoreName());`，`:211` `finalPrice`、`:215` `commissionPrice`、`:217` `billPrice`
- 生成逻辑：`.../order/serviceimpl/StoreFlowServiceImpl.java:85` `payOrder`，`:93` `new StoreFlow(order, item, FlowTypeEnum.PAY)` —— **按 orderItem 逐条记账，每条都带订单的 storeId**

结论：一次买家支付 → N 张子单 → 按明细条数生成 N×M 条店铺流水；平台佣金在流水上按店铺独立计算（`billPrice = 结算基数 - 平台佣金 - 分销佣金`）。**分摊不需要算法，因为下单前就已经切开了。**

---

## 5. 售后：`framework/src/main/java/cn/lili/modules/order/aftersale`

- 实体 `.../aftersale/entity/dos/AfterSale.java:23` `@TableName("li_after_sale")`；`:32` sn、`:35` orderSn、`:51` storeId、`:54` storeName、`:72` flowPrice、`:125` applyRefundPrice、`:128` actualRefundPrice → **售后单自带 storeId，是独立的一等隔离单元**
- 店铺归属在**建单时从 Order 继承**：`.../aftersale/serviceimpl/AfterSaleServiceImpl.java:474-475` `afterSale.setStoreId(order.getStoreId()); afterSale.setStoreName(order.getStoreName());`（前置 `:469` `OperationalJudgment.judgment(order)`）
- 建单入口：`AfterSaleServiceImpl.java:247` `saveAfterSale`；审核 `:260` `review(String afterSaleSn, String serviceStatus, String remark, Double actualRefundPrice)`；全程鉴权点 `:262/:315/:346/:359/:398/:427`
- 售后地址按店铺取：`AfterSaleServiceImpl.java:447`（取 `storeId` 后查店铺地址）
- 查询隔离 `.../aftersale/entity/vo/AfterSaleSearchParams.java:90-94`（MEMBER → member_id / STORE → store_id）、`:98-100`（MANAGER + storeId 可选过滤）

三端：

- 商家 `manager-api/src/main/java/cn/lili/controller/seller/order/AfterSaleStoreController.java:34` `/store/order/afterSale`、`:44` judgment、`:80` PUT `/review/{afterSaleSn}`、`:96` `/confirm`
- 平台 `manager-api/src/main/java/cn/lili/controller/manager/order/AfterSaleManagerController.java:30` `/manager/order/afterSale`、`:79` PUT `/refund/{afterSaleSn}`（平台强制退款）、`:93` PUT `/review`
- 买家 `buyer-api/src/main/java/cn/lili/controller/order/AfterSaleBuyerController.java:38` `/buyer/order/afterSale`、`:83` POST `/save/{orderItemSn}`、`:94` delivery、`:105` cancel

**退款金额回落店铺**：`framework/src/main/java/cn/lili/modules/payment/kit/RefundSupport.java:46` `refund(AfterSale)`，`:52` 全额回卡仅记流水（`storeFlowService.refundOrder`），`:69` `payment.refund(refundLog)`，`:72` `storeFlowService.refundOrder(afterSale);`；`StoreFlowServiceImpl.java:137` `refundOrder(AfterSale)`，`:145-146` `setStoreId(afterSale.getStoreId())`。
→ 资金链是「买家 → 支付渠道 → 退款 → 店铺负向流水」，**每一笔都能定位到 storeId**，不存在"退款分摊到多店"的计算。

订单取消同理：`OrderServiceImpl.java:386` `cancel` → `:408` `refundCanceledOrderBySplit`、`:410` `storeFlowService.orderCancel(orderSn)`；系统取消 `:423` `systemCancel`。

---

## 6. 促销：`framework/src/main/java/cn/lili/modules/promotion`

### 6.1 基类决定档位

`.../promotion/entity/dos/BasePromotions.java:27` `storeName`、`:30` `storeId` —— **所有促销活动的公共基类都带店铺归属**。平台级活动用占位店铺表示：`.../promotion/tools/PromotionTools.java:33` `PLATFORM_ID = "0"`、`:34` `PLATFORM_NAME = "platform"`。

### 6.2 逐活动结论

| 活动 | 档位 | 证据 |
|---|---|---|
| 优惠券 Coupon | 店铺级为主 + 平台券（承担比例） | `Coupon.java:55` `storeCommission`（平台券店铺承担比例）；店铺端 `CouponStoreController.java:37` `/store/promotion/coupon`、`:71/:85` 强制 `setStoreId(currentUser)`；`:52-53/:108` 列表按 storeId；会员券归属 `MemberCoupon.java:36` storeId |
| 满减 FullDiscount | 店铺级，店铺自建自审 | `FullDiscountStoreController.java:32`、`:42/:75` `setStoreId(currentUser.getStoreId())`，无审核接口 |
| 拼团 Pintuan | 店铺级，店铺自建自审 | `PintuanStoreController.java:41`、`:56/:75/:86/:100` storeId |
| 限时折扣 FlashDiscount | 店铺级，店铺自建自审 | `FlashDiscountStoreController.java:26`、`:35/:49/:60` storeId |
| 秒杀 Seckill | **平台级活动 + 店铺申请挂货** | `Seckill.java:51` `storeIds`（参与店铺白名单）、`:64-65` 构造器 `setStoreName(PLATFORM_NAME)/setStoreId(PLATFORM_ID)` |
| 秒杀申请 SeckillApply | 店铺级申请记录 | `SeckillApply.java:46` storeId、`:49` storeName |
| 积分商品 PointsGoods | 平台创建，storeId 随 SKU 带入 | `PointsGoodsServiceImpl.java:78` `pointsGoods.setStoreId(goodsSku.getStoreId())`；无 seller 控制器，只有 manager 端 |
| 砍价 Kanjia | 平台级 | 只有 `KanJiaActivityGoodsManagerController`，无 seller 控制器 |

### 6.3 秒杀的"申请-审核"链路其实是"申请即生效"

`.../promotion/serviceimpl/SeckillApplyServiceImpl.java`：

- `:161` `public void addSeckillApply(String seckillId, String storeId, List<SeckillApplyVO> ...)`
- `:178` `if (!goodsSku.getStoreId().equals(storeId)) { continue; }` —— **店铺只能给自己店铺的商品报名**（这是唯一的归属校验）
- `:187` `seckillApply.setPromotionApplyStatus(PromotionsApplyStatusEnum.PASS.name());` —— **直接置 PASS**
- `:196` saveBatch、`:206` `PromotionTools.promotionGoodsInit(...)`、`:213` `seckillService.syncSeckillScope(seckill, originList)`

平台端 `SeckillManagerController.java:29` `/manager/promotion/seckill`：`:61-62` 全量活动、`:85-86` 全量申请列表（不按店铺过滤）、`:93-95` 删除申请 —— **没有"审核通过/驳回"接口**。店铺端 `SeckillStoreController.java:32` `/store/promotion/seckill`、`:48-50` 按 storeId 查自己的申请、`:64` judgment、`:70-72` `POST /apply/{seckillId}` 传 storeId、`:79` 删除。

结论：秒杀的隔离是「平台开活动 + 店铺往自己的坑位里挂货 + 平台可事后删除」，**审核环节在代码中不存在**（只有 `PromotionsApplyStatusEnum` 枚举与 PASS 赋值）。二开若要平台先审后挂，需新增 PENDING 分支与平台审核接口。

### 6.4 券在渲染阶段的店铺归属

`CouponRender.java:147` 店铺券按 `cartSkuVO.getStoreId().equals(memberCoupon.getStoreId())` 只作用于本店 SKU；`:282-283` 平台券/店铺券走不同分支；`:285` 平台券且 `storeCommission > 0` 时把承担额写到 `siteCouponPoint`（`:294/:327`）。→ **平台券可以用"店铺承担比例"跨店分摊成本，这是全链路唯一的真实"跨店金额分摊"点。**

---

## 7. 多商户支持完成度评估

| 能力 | 完成度 | 依据 |
|---|---|---|
| 商品按店铺归属 | ★★★★★ 完整 | Goods/GoodsSku 双写 storeId + 三层权限 wrapper（`GoodsServiceImpl.java:813`） |
| 商品审核 | ★★★☆☆ 平台独有，店铺不能自审、无申诉流程 | `GoodsManagerController.java:101`，seller 端无 audit |
| 购物车按店铺分组 | ★★★★☆ 完整但纯内存，无落库/无跨端同步保障 | `CheckDataRender.java:178`、`CartServiceImpl.java:242` |
| 下单拆单 | ★★★★★ 一店一单，天然隔离 | `OrderServiceImpl.java:219-222` |
| 订单店铺隔离 | ★★★★☆ Order 有 storeId，OrderItem 缺失 | `Order.java:53`、`OrderItem.java` |
| 金额分摊 | ★★★★★ 无算法，逐级累加 | `CartPriceRender.java:47-83`、`StoreFlow.java:211-217` |
| 改价 | ★★☆☆☆ 只能单店改，无跨店/整单批量改价 | `OrderPriceServiceImpl.java:59,93` |
| 售后店铺隔离 | ★★★★★ 独立 storeId，从 Order 继承 | `AfterSale.java:51`、`AfterSaleServiceImpl.java:474-475` |
| 退款回流 | ★★★★☆ 按店铺记负向流水，按 split 退礼品卡/现金 | `RefundSupport.java:52,72` |
| 促销店铺化 | ★★★★☆ 券/满减/拼团/折扣店铺自建；积分商品/砍价仅平台 | `BasePromotions.java:30` 等 |
| 秒杀申请审核 | ★★☆☆☆ 有申请无审核（申请即 PASS） | `SeckillApplyServiceImpl.java:187` |
| 平台券跨店成本分摊 | ★★★☆☆ 有比例字段与计算，但仅记录到券侧 `siteCouponPoint` | `Coupon.java:55`、`CouponRender.java:285` |

**总体**：交易主链（购物车→下单→支付→售后→结算）的店铺隔离是**结构性的、位置正确的**（边界在 `li_order` / `li_after_sale` / `li_store_flow`），不是事后打补丁。缺口集中在三处：① `li_order_item` 无 storeId（统计/对账要 join）；② 改价只支持单店；③ 秒杀审核环节缺失。

---

## 8. 二次开发改动清单（按 商品 → 购物车 → 下单 → 支付 → 售后 顺序）

### 商品
1. **统计/报表要商品级店铺维度**：给 `li_order_item` 加 `store_id`（脚本见 `DB/` 目录现有迁移风格），落库点 `OrderItem.java:186-214` 构造器补 `this.setStoreId(cartVO.getStoreId())`，避免全链路 join `li_order`。
2. **店铺自审/申诉**：`GoodsAuthEnum` 增 `APPEAL` 之类状态，在 `manager-api/.../seller/goods/GoodsStoreController.java`（`:52` 之后）新增 commit/appeal 接口，复用 `GoodsServiceImpl.java:384` `auditGoods` 的反向路径（店铺侧只能改自己 goodsIds → 用 `getUpdateWrapperByStoreAuthority()`）。
3. **改店铺归属/店铺迁移**：需同时改 `Goods.storeId` 与 `GoodsSku.storeId`；建议新增 service 方法集中处理（现有仅 `GoodsServiceImpl.java:784` 新增时写一次）。
4. **关店级联**：`GoodsServiceImpl.java:161` `underStoreGoods` 已覆盖下架，但未处理进行中订单与活动，二开关店流程需补挂 `Promotions`（`BasePromotions.storeId`）与 `SeckillApply`。
5. **注意**：`getUpdateWrapperByStoreAuthority()`（`:813-818`）在非 STORE 角色时不加 storeId，任何新增店铺侧接口必须自己再校验一次角色。

### 购物车
6. **购物车 key 只按会员**（`CartServiceImpl.java:242`）：若要多端（H5/小程序/APP）独立购物车，需把 cartType 之外再加端标识，否则同会员多端互相覆盖。
7. **分组字段来源单一**：`CartSkuVO.java:118-119` 的 storeId 来自 `goodsSku`；如果二开引入"虚拟店铺商品"（如平台自营池），必须保证 sku.storeId 有值，否则 `CheckDataRender.java:178` 的 `groupingBy` 会产生 `null` 分组键（`Collectors.groupingBy` 会 NPE）。
8. **空店铺 cartVO 不剔除**（`CheckedFilterRender.java:35-41`）：二开若做"按店铺结算"需在此处过滤 `checkedSkuList` 为空的 CartVO，否则会生成 0 元订单。
9. **运费按店铺**：`SkuFreightRender`（`.../cart/render/impl/SkuFreightRender.java`）在店铺级 PriceDetailDTO 上算运费，跨店包邮规则改动要落在这里而不是 Order。

### 下单
10. **拆单逻辑已成型**（`OrderServiceImpl.java:219-222`），二开加"按店铺+发货仓拆单"应改 `CheckDataRender.java:178` 的 groupingBy key（如 `storeId + warehouseId`），而不是改 `intoDB`。
11. **父单无 storeId**（`Trade.java:23-31`）：若需要"商家端看到父单级别的合并信息"，需新增 `trade_store` 关联表，或让商家端按 `tradeSn group by store_id` 聚合。
12. **改价扩展**：新增 tradeSn 级批量改价接口，落点 `TradeServiceImpl.java:180` `updateTradePrice` 与 `OrderPriceServiceImpl.java:129-139` 的占比拆分；需注意 `AllowOperation.java:102-103` 的"仅未付款可改价"约束会被绕过风险。
13. **状态机**：`OrderStatusEnum` 是多状态位并行，二开新增状态（如"待分账"）需同步 `AllowOperation` 与 `OrderServiceImpl.java:504/386/618` 三处判定分支。

### 支付
14. **父单支付、子单入账**（`TradeCashier.java:67` → `TradeServiceImpl.java:167-173`）：二开接多渠道分账（微信/支付宝分账 API）应替换 `StoreFlowServiceImpl.java:85-93` 的流水生成，保持 `setStoreId(order.getStoreId())`（`StoreFlow.java:191`）不变。
15. **平台券成本分摊**（`Coupon.java:55` + `CouponRender.java:285,294`）：目前只把 `siteCouponPoint` 记在券侧；若要做真实分账扣减，需要在 `StoreFlow.java:215` `setCommissionPrice` 处叠加店铺承担额。
16. **支付超时/关单**：`OrderServiceImpl.java:423` `systemCancel` 按单张子单取消 → 父单需在 `TradeServiceImpl` 侧补"全部子单取消则父单关闭"的收敛逻辑（当前代码未见）。

### 售后
17. **售后店铺归属已完整**（`AfterSaleServiceImpl.java:474-475`）；二开"跨店合并售后"（一次申请退多个店铺）需新增 `after_sale_group` 概念，现有实体是严格 1 售后单 : 1 orderItemSn（`AfterSale.java:38`）。
18. **售后审核权限**：商家端 `AfterSaleStoreController.java:80` 与平台端 `AfterSaleManagerController.java:93` 共用 `review`，靠 `OperationalJudgment` 分流；二开新增"平台复核"需在 `AfterSaleServiceImpl.java:260` 内按角色分支，否则商家仍能直接终审。
19. **退款金额**：`applyRefundPrice`（`:125`）与 `actualRefundPrice`（`:128`）分离，二开"部分退运费/退优惠"需在 `AfterSaleServiceImpl.java:260` 之后补 `refundPrice` 重算，并同步 `StoreFlowServiceImpl.java:137` `refundOrder` 的金额来源。
20. **售后地址**：`AfterSaleServiceImpl.java:447` 按 `storeId` 取店铺地址；多仓/多退货地址场景需扩展为"按 orderItem 的仓库"。

---

## 9. 需要注意的坑（二开前必须知道）

1. **`li_order_item` 无 storeId**：任何"按店铺统计商品销量"的 SQL 必须 `join li_order o on o.sn = i.order_sn`，否则一定串店。
2. **鉴权是反射式的**（`OperationalJudgment.java:23-24`）：实体必须有 `storeId`/`memberId` 字段名，重命名或换成 VO 会导致权限判断异常。
3. **`Collectors.groupingBy` 对 null key 抛 NPE**（`CheckDataRender.java:178`）：商品 storeId 为空会直接白屏。
4. **购物车在 Redis**（`CartServiceImpl.java:252`）：改 Cart 结构后旧缓存反序列化失败会走 `:256-261` 的报错分支（"购物车数据读取失败，请刷新重试"），上线需清 key 或加版本号。
5. **秒杀无审核**（`SeckillApplyServiceImpl.java:187`）：如果业务要求"平台审核店铺报名"，这是必须补的功能缺口，不是配置问题。
6. **平台券店铺承担仅记录不扣款**（`CouponRender.java:285`）：财务对账会发现平台券成本没有真正从店铺结算中扣除。
