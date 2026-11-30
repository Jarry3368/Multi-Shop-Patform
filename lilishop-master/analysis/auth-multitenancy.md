# lilishop 4.3 认证 / 鉴权 / 多租户隔离分析报告

> 分析对象：`E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\lilishop-master`（2183 个 java 文件）
> 方法：静态阅读为主 + 全库 grep 统计。源码零改动。所有结论后缀 `相对路径:行号`。
> 说明：本仓库顶层只有 `buyer-api / config / DB / framework / im-api / manager-api` 六个目录，**没有独立的 member、permission 模块**，业务代码全部落在 `framework/src/main/java/cn/lili/modules/` 下。

---

## 0. 结论速览（先给答案）

| 问题 | 结论 | 关键证据 |
|---|---|---|
| 是否有自动数据权限/多租户拦截器 | **没有**。MyBatis-Plus 只注册了分页拦截器 | `framework/src/main/java/cn/lili/mybatis/mybatisplus/MybatisPlusConfig.java:20-33` |
| 多商户隔离怎么实现的 | **100% 业务代码手写 `store_id` 条件**：67 处 `getCurrentUser().getStoreId()`、4 个参数 DTO 内嵌 `queryWrapper()` 注入、112 处 `OperationalJudgment.judgment()` | 见 §6 |
| AuthUser 是否携带 storeId | **带**，且同时带 `clerkId`、`isSuper`；另有 `tenantId` 但全链路未使用 | `framework/src/main/java/cn/lili/common/security/AuthUser.java:61,66,78,83` |
| 平台管理员与商家账号是否两套 | **完全两套**：`li_admin_user/li_role/li_menu` vs `li_clerk/li_store_role/li_store_menu`；商家登录用的是 Member 账号 | `framework/.../permission/entity/dos/Role.java:18`、`framework/.../member/entity/dos/StoreRole.java:19`、`manager-api/.../seller/passport/StorePassportController.java:53-61` |
| 鉴权粒度 | **URL 级**（前缀通配匹配），无 `@PreAuthorize`（全库 0 处），无行级授权 | `manager-api/.../security/ManagerAuthenticationFilter.java:114-139`、`StoreAuthenticationFilter.java:147-186` |
| 商家菜单按角色下发的接口 | `GET /store/menu/memberMenu` | `manager-api/src/main/java/cn/lili/controller/seller/permission/StoreMenuController.java:45-48` |

---

## 1. 用户类型与缓存键规则

### 1.1 UserEnums：5 种身份

```java
MEMBER("客户"), STORE("商家"), MANAGER("管理员"), SYSTEM("系统"), SEAT("坐席")
```
`framework/src/main/java/cn/lili/common/security/enums/UserEnums.java:14-18`

- 无数字 value，`name()` 即身份串（`MANAGER`/`STORE`/`MEMBER`…），直接拼进 Redis key 和 `ROLE_xxx` 权限名。
- `SEAT`（坐席）只服务 im-api，`SYSTEM` 用于系统内部调用。

### 1.2 CachePrefix 与 UserEnums 的组合方式

`framework/src/main/java/cn/lili/cache/CachePrefix.java`：

| 枚举 | 行 | 用途 |
|---|---|---|
| `ACCESS_TOKEN` | 41 | 登录态存活标记（值为 1） |
| `REFRESH_TOKEN` | 45 | 刷新令牌存活标记 |
| `PERMISSION_LIST` | 57 | 已解析的 URL 权限列表缓存 |
| `STORE_USER_MENU` | 502 | 店铺店员菜单树缓存 |
| `USER_MENU` | 506 | 平台管理员菜单缓存 |
| `MENU_USER_ID` | 495 | 菜单-用户映射 |
| `ADMIN_URL_ROLE` | 179 / `STORE_URL_ROLE` 184 | URL-角色配置 |
| `DEPARTMENT_IDS` | 61 | 部门 id 集合 |

拼装规则（同文件）：

- `getPrefix()` :581 → `"{NAME}_"`
- `getPrefix(UserEnums)` :602 → `"{NAME_USERENUM}_"`（如 `ACCESS_TOKEN_MANAGER_`）
- `getPrefix(UserEnums, String custom)` :614 → `"{NAME_USERENUM}_{custom}_"`

实际 key 形如：`ACCESS_TOKEN_STORE_{memberId}{jwt}`。

源码注释已经把设计意图写死了（`framework/src/main/java/cn/lili/cache/CachePrefix.java:596-600`）：

> 三端（buyer/manager/store）都有独立用户体系，需分开登录，否则 Redis 里的权限会互相冲突。

**含义**：同一个自然人（Member）可以在 buyer 端和 store 端各持一份 token，互不顶替；`MANAGER` 与 `STORE` 的 token 也天然隔离。

---

## 2. Token 生成、续期、失效

### 2.1 TokenUtil（通用实现）

`framework/src/main/java/cn/lili/common/security/token/TokenUtil.java`

- `createToken(AuthUser)` :40
  - accessToken 有效期 = `tokenProperties.getTokenExpireTime()` 分钟；
  - 写 Redis：`ACCESS_TOKEN.getPrefix(role, id) + accessToken = 1`（:45-46）；
  - refreshToken 有效期 = `longTerm ? 15*24*60 : expire*2`（:48），同样写标记（:51）。
- `refreshToken(old)` :64 —— 验签 → 取 `userContext` claim → **Redis 里存在该 refreshToken 才续期**（:90-107）→ 删除旧 refresh（:110）；否则抛 `USER_AUTH_EXPIRED`（:113）。
- 私有 `createToken` :125 —— `.claim("userContext", gson.toJson(authUser))` + `.subject(username)` + `.expiration(...)` + `.signWith(SecretKeyUtil.generalKey())`。

JWT 结构：`sub`=username，自定义 claim `userContext`=AuthUser 的 **全量 JSON 快照**。→ 见 §9 P4 的"快照陷阱"。

抽象基类 `framework/src/main/java/cn/lili/common/security/token/base/AbstractTokenGenerate.java:14-36`：只定义 `createToken(T, Boolean)` / `refreshToken(String)`，默认 `role = UserEnums.MANAGER`。

### 2.2 商家端 token：StoreTokenGenerate

`framework/src/main/java/cn/lili/modules/member/token/StoreTokenGenerate.java`（168 行）

```java
createToken(Member member, Boolean longTerm)            // :52
  member.getHaveStore()                                 // :53  必须先开店
  clerkService.getClerkByMemberId(member.getId())       // :57  取店员档案
    null      -> CLERK_NOT_FOUND_ERROR                  // :60
    status=false -> CLERK_DISABLED_ERROR                // :63
  storeMenuRoleService.findAllMenu(clerkId, memberId)   // :66
  cache.put(PERMISSION_LIST.getPrefix(STORE)+memberId, permissionList(...)) // :68
  storeService.getById(clerk.getStoreId())              // :70
  AuthUser.builder().id(member.id).role(STORE)
      .isSuper(clerk.getIsSuper())                      // :80
      .clerkId(clerk.getId())                           // :81
      .face(store.getStoreLogo())
      .storeId(store.getId())                           // :83
      .storeName(...).longTerm(...)
```

`permissionList(...)` :101 —— 每个菜单的 `permission` 字段按逗号 split；`menu.getSuper()==true` 进 `superPermissions`，否则 `queryPermissions`；末行 `queryPermissions.removeAll(superPermissions)`（:134）。即 **"可写" URL 从"可读"集合中剔除**。

`initPermission` :150 —— 硬编码兜底权限：

| 级别 | URL |
|---|---|
| super | `/store/menu*`、`/store/passport/login/logout*`、`/store/passport/login*` |
| query | `/store/settings/storeSettings*`、`/store/other/article*`、`/store/statistics/index*` |

### 2.3 平台端 token：ManagerTokenGenerate

`framework/src/main/java/cn/lili/modules/system/token/ManagerTokenGenerate.java`（141 行）

- `createToken(AdminUser, longTerm)` :42 —— builder **不设 storeId、不设 tenantId**，`isSuper = adminUser.getIsSuper()`；权限写 `PERMISSION_LIST.getPrefix(MANAGER)+id`（:55）。
- `initPermission` :119 —— super：`/manager/passport/user/info*`、`/edit*`、`/editPassword*`、`/logout*`；query：`/manager/statistics*`、`/manager/permission/menu*`、`/manager/goods/category*`、`/manager/setting/region*`。

### 2.4 三端登录入口

| 端 | 路径 | 实现 |
|---|---|---|
| 平台 | `POST /manager/passport/user/login` | `manager-api/src/main/java/cn/lili/controller/manager/passport/AdminUserManagerController.java:59-72` → `adminUserService.login` → `AdminUserServiceImpl.java:124-130`（`new BCryptPasswordEncoder().matches`，:130） |
| 商家 | `POST /store/passport/login/userLogin` | `manager-api/src/main/java/cn/lili/controller/seller/passport/StorePassportController.java:53-61`，滑块校验通过后 `memberService.usernameStoreLogin` |
| 商家 | `POST /store/passport/login/smsLogin` | 同文件 :66-75 → `mobilePhoneStoreLogin` |
| 商家 | `POST /store/passport/login/logout` | 同文件 :78-82 → `logout(UserEnums.STORE)` |
| 商家 | `GET /store/passport/login/refresh/{refreshToken}` | 同文件 :123-126 |
| 买家 | `POST /buyer/passport/login/...` | `buyer-api` + `BuyerAuthenticationFilter`（`buyer-api/src/main/java/cn/lili/security/BuyerSecurityConfig.java:59`） |

**商家没有独立账号表**：登录凭证就是 `li_member` 的 username/password，`li_clerk` 只负责"这个会员是某个店铺的店员/店主"。见 §7。

---

## 3. UserContext 与 AuthUser

### 3.1 AuthUser 字段

`framework/src/main/java/cn/lili/common/security/AuthUser.java`

| 字段 | 行 | 说明 |
|---|---|---|
| `username` | 25 | 登录名 |
| `nickName` | 30 | |
| `face` | 35 | 商家端被塞成店铺 Logo |
| `id` | 40 | MEMBER→memberId，MANAGER→adminUserId，STORE→**memberId**（不是 clerkId） |
| `longTerm` | 49 | 是否长效 token（`@Builder.Default false`） |
| `role` | 55 | UserEnums |
| **`storeId`** | 61 | 仅 STORE 角色有值 |
| **`clerkId`** | 66 | 店员档案 id |
| `storeName` | 72 | |
| **`isSuper`** | 78 | 店主/超级管理员标记 |
| `tenantId` | 83 | 注释写"租户id"，**全链路未赋值、未读取** |

**没有 `roleIds`，没有权限字符串列表** —— 权限只存在 Redis `PERMISSION_LIST`（见 §5），不进 JWT，所以改权限后不需要重新登录（但改了角色/状态需要清缓存，见 §9）。

### 3.2 UserContext 还原当前用户

`framework/src/main/java/cn/lili/common/security/context/UserContext.java`

- `getCurrentUser()` :32 —— 从 `RequestContextHolder` 取 request，读 header `accessToken`，调 `getAuthUser(token)`。
- `getAuthUser(String token)` :90 —— `Jwts.parser().verifyWith(SecretKeyUtil.generalKeyByDecoders())` 验签 → claims 取 `userContext`（:100）→ Gson 反序列化为 `AuthUser`（:101）。**不查库、不校验 Redis**，:102 用 catch-all 吞掉异常返回 `null`。
- `getAuthUser(Cache cache, String token)` :62 —— 额外校验 `ACCESS_TOKEN.getPrefix(role,id)+token` 是否存在于 Redis（:67），但同样 catch 后返回 `null`（:71-73）。
- `getUuid()` :46 / `getCurrentUserToken()` :76 / `settingInviter()` :111（读 `inviter` header）。

Header 常量：`framework/src/main/java/cn/lili/common/security/enums/SecurityEnum.java:13`（`accessToken` / `userContext` / `secret` / `uuid` / `inviter`）。

**风险点**：`getCurrentUser()` 版本完全不校验 Redis 存活标记 → 只要拿到一个未过期 JWT 且签名密钥不换，即使已登出也能通过 `UserContext` 还原身份。真正的拦截发生在 Filter（§4），它才会查 Redis。任何绕过 Filter 的路径（异步线程、MQ 消费、内部调用）都会失去"登出即失效"能力。

---

## 4. 过滤器链（三端）

### 4.1 manager-api：3 条链

`manager-api/src/main/java/cn/lili/security/ManagerStoreSecurityConfig.java`（122 行，`@EnableWebSecurity` + `@EnableMethodSecurity(prePostEnabled=true)`）

| 链 | 行 | securityMatcher | 规则 | 挂的 Filter |
|---|---|---|---|---|
| `storeSecurityFilterChain` | :48-72（@Order(20) :49） | `/store/**`（:53） | ignored → permitAll，其余 authenticated（:55-56） | `StoreAuthenticationFilter(authManager, storeTokenGenerate, storeMenuRoleService, clerkService, cache)`（:69-70） |
| `managerSecurityFilterChain` | :74-100（@Order(30) :75） | `/manager/**`（:78） | 循环 permitAll(ignored) + authenticated（:81-84） | `ManagerAuthenticationFilter(authManager, menuService, managerTokenGenerate, cache, ignoredUrlsProperties)`（:97-98） |
| `commonSecurityFilterChain` | :102-121（@Order(100) :103） | 其余所有路径 | **`anyRequest().permitAll()`**（:110） | 无 |

三条链共同点：CSRF off、formLogin off、httpBasic off、`frameOptions.disable()`、`SessionCreationPolicy.STATELESS`（仅前两条）、`AuthenticationEntryPoint` 统一返回 403 `"未登录或token失效"`。

### 4.2 放行清单（ignored.urls）

`manager-api/src/main/resources/application.yml`（`ignored.urls`）：

```
/editor-app/**  /weixin/**  /source/**
/manager/passport/user/login
/manager/passport/user/refresh/**
/manager/other/customWords
/manager/common/slider/**  /manager/common/site/**  /manager/common/region/**
/store/passport/login/**            ← 含 refresh 与所有登录方式
/store/passport/login/refresh/**
/store/common/slider/**  /store/common/sms/**  /store/common/site/**  /store/common/region/**
/store/common/IM
/v3/api-docs  /v3/api-docs/**
/swagger-ui**  /favicon.ico
/static/**  /public/**  /resources/**  /META-INF/resources/**
```

绑定类：`framework/src/main/java/cn/lili/common/properties/IgnoredUrlsProperties.java`（`@ConfigurationProperties(prefix = "ignored")`，`List<String> urls`）。

⚠️ 注意：`/store/passport/login/**` 一条就把 `logout` 和 `refresh` 都放行了 —— `/store/passport/login/logout` 实际不经过 Filter（登出逻辑自己从 header 取 token，`StorePassportController.java:78-82`）。

### 4.3 buyer-api 与 im-api

- `buyer-api/src/main/java/cn/lili/security/BuyerSecurityConfig.java`：`@Order(10)` 链匹配 `/buyer/**`（:43），ignored permitAll + authenticated（:45-46），挂 `BuyerAuthenticationFilter`（:59）；`@Order(100)` 兜底链 `anyRequest().permitAll()`（:65-71）。
- `im-api/src/main/java/cn/lili/security/ImSecurityConfig.java`：`@Order(1)` 链匹配 `/im/**`、`/seat/**`、`/store/seat/**`、`/manager/seat/**`、`/lili/webSocket/**`（:31），**`anyRequest().permitAll()`（:33）** —— IM/坐席接口不做认证，鉴权在业务层自行处理。

### 4.4 manager-api 的路径覆盖情况

全库统计 `manager-api` 共 193 个 controller，类级 `@RequestMapping` 前缀分布：`/manager` 131 个、`/store` 62 个，**没有落在两者之外的 controller**。所以 `commonSecurityFilterChain` 的 `permitAll` 目前不暴露业务接口，但它是"新增一个非 /manager /store 前缀的 controller 就默认全开"的结构性隐患。

---

## 5. 鉴权算法：URL 通配匹配 + isSuper 短路

### 5.1 ManagerAuthenticationFilter

`manager-api/src/main/java/cn/lili/security/ManagerAuthenticationFilter.java`（199 行，`extends BasicAuthenticationFilter`）

1. `doFilterInternal` :69
   - 用 `PatternMatchUtils.simpleMatch` 跳过 `ignoredUrlsProperties.getUrls()`（:75-80）—— **manager 版有这层跳过，store 版没有**；
   - 读 header `accessToken`（:83），为空直接放行到后续链（:85-88）。
2. `getAuthentication` :168
   - 验签 + 反序列化 AuthUser；
   - 校验 `ACCESS_TOKEN.getPrefix(UserEnums.MANAGER, id) + jwt` 在 Redis（:182）；
   - 产出 `new SimpleGrantedAuthority("ROLE_" + role.name())`（:184），`authentication.setDetails(authUser)`（:186）。
3. `customAuthentication` :114 —— 真正的权限判定：
   ```java
   if (Boolean.FALSE.equals(authUser.getIsSuper())) {          // :119 超管直接跳过全部鉴权
       List<String> permissions = cache.get(PERMISSION_LIST.getPrefix(MANAGER) + id); // :120
       if (permissions == null) permissions = managerTokenGenerate.permissionList(
                                        menuService.findAllMenu(id));                  // :125 回落 DB
       // GET：命中 SUPER 或 QUERY 模式即通过（:130-131）
       // 非 GET：只认 SUPER（:138）
       // 否则 → ResponseUtil 输出 400 "权限不足" + throw NoPermissionException（:133-135）
   }
   ```
   → **判定对象是"请求 URL 是否命中某个菜单的 permission 通配串"，与数据行无关。**

### 5.2 StoreAuthenticationFilter

`manager-api/src/main/java/cn/lili/security/StoreAuthenticationFilter.java`（203 行）

- `getAuthentication` :99 —— 校验 `ACCESS_TOKEN.getPrefix(UserEnums.STORE, id) + jwt`（:113）。**用 MANAGER 的 token 打 `/store/**` 会因 key 前缀不匹配而失败**，两端互不通用。
- `customAuthentication` :147 —— `isSuper==false` 才鉴权（:153）；缓存 key `PERMISSION_LIST.getPrefix(STORE)+id`（:155）；未命中时 `clerkService.getClerkByMemberId(authUser.getId())`（:161）→ `storeTokenGenerate.permissionList(storeMenuRoleService.findAllMenu(clerk.getId(), authUser.getId()))`（:163）；GET 判 SUPER/QUERY，非 GET 判 SUPER（:168-185）。
- **本类没有 ignored-url 跳过逻辑**，`/store/passport/login/**` 的放行完全依赖 `ManagerStoreSecurityConfig.java:55`（`requestMatchers(ignored).permitAll()`）。两者语义重叠但不等价：若哪天 ignored 列表里的 URL 不在 securityMatcher 内，Filter 仍会对已认证用户做权限判定。

### 5.3 权限数据的来源链路

```
li_store_menu.permission (平台维护的全局模板)
   ↑ li_store_menu_role(role_id, menu_id, store_id, is_super)
      ↑ li_clerk_role(clerk_id, role_id)  ∪  li_store_department_role(department_id, role_id)
         ↑ li_clerk(clerk_id → member_id, store_id, department_id, is_super, shopkeeper)
```

SQL 见 `framework/src/main/java/cn/lili/modules/member/mapper/StoreMenuMapper.java:19`（注解 SQL，无 XML）：

```sql
SELECT menu.* FROM li_store_menu menu
WHERE menu.id IN (
  SELECT rm.menu_id FROM li_store_menu_role rm
   WHERE rm.role_id IN (SELECT ur.role_id FROM li_clerk_role ur WHERE ur.clerk_id = #{userId})
      OR rm.role_id IN (SELECT dr.role_id FROM li_store_department_role dr
                         WHERE dr.department_id =
                           (SELECT department_id FROM li_clerk au WHERE au.id = #{userId})))
```

平台侧同构：`framework/src/main/java/cn/lili/modules/permission/mapper/MenuMapper.java:19`（`li_role_menu` / `li_user_role` / `li_department_role` / `li_admin_user`）。

**两条 SQL 都只按 `clerk_id`/`user_id` 收口，不带 `store_id`**。安全性 100% 依赖"一个 memberId 只能有一条 li_clerk 记录"这个不变量（见 §7.3）。这是整套模型最脆的一环。

---

## 6. 多租户 / 数据权限：没有拦截器（硬证据）

### 6.1 唯一的 MyBatis 拦截器是分页

`framework/src/main/java/cn/lili/mybatis/mybatisplus/MybatisPlusConfig.java` 全文 34 行：

```java
@Bean
public MybatisPlusInterceptor mybatisPlusInterceptor() {          // :20
    MybatisPlusInterceptor interceptor = new MybatisPlusInterceptor();
    interceptor.addInnerInterceptor(new PaginationInnerInterceptor(DbType.MYSQL)); // :22 ← 仅此一个
    // 被注释掉的是 BlockAttackSqlParser（:26-31）
    return interceptor;
}
```

全库 grep `InnerInterceptor|TenantLineInnerInterceptor|DataPermission|@DataScope|DataScope`：**只命中本文件 2 处 + 测试配置** `framework/src/test/java/cn/lili/it/search/SearchMysqlITConfig.java:78`（同样是分页）。

→ **没有 TenantLineInnerInterceptor，没有 @DataScope AOP，没有任何自动租户条件注入。**

### 6.2 隔离靠三种手写手法

**(a) Controller 里从 UserContext 取 storeId（67 处 / 23 个文件）**

```
framework/.../member/serviceimpl/ClerkServiceImpl.java            9 处
framework/.../member/serviceimpl/StoreRoleServiceImpl.java        4 处
manager-api/.../seller/appointment/AppointmentStoreController.java 25 处
manager-api/.../seller/goods/GoodsStoreController.java            4 处
manager-api/.../seller/common/UploadStoreController.java:96,120,155
...
```

写法示例：`manager-api/src/main/java/cn/lili/controller/seller/order/AfterSaleStoreController.java:52-53`

```java
String storeId = Objects.requireNonNull(UserContext.getCurrentUser()).getStoreId();
searchParams.setStoreId(storeId);
```

**(b) 查询参数 DTO 内部注入租户条件（只有 4 个类这么做）**

| 类 | 行 | 逻辑 |
|---|---|---|
| `framework/.../order/order/entity/dto/OrderSearchParams.java` | 137-161 | `role==STORE` → `wrapper.eq("o.store_id", currentUser.getStoreId())`（:152）；`role==MANAGER && storeId 非空` → 按参数过滤（:155-156）；`role==MEMBER && memberId==null` → 按 `o.member_id` 过滤（:159） |
| `framework/.../order/aftersale/entity/vo/AfterSaleSearchParams.java` | 89-101 | MEMBER→`member_id`（:92）、STORE→`store_id`（:96）、MANAGER→可选 storeId（:99） |
| `framework/.../distribution/entity/dto/DistributionGoodsSearchParams.java` | 62 | `eq("dg.store_id", currentUser.getStoreId())` |
| `framework/.../promotion/entity/dto/search/KanjiaActivityGoodsParams.java` | 39 | 仅 MEMBER 特判 |

这是全项目里最接近"数据权限"的机制，但它是**逐 DTO 手写的约定，不是框架能力**：新增列表接口若忘了在自己 DTO 里写这段，就直接全表返回。

**(c) 对象级校验工具 OperationalJudgment（112 处调用）**

`framework/src/main/java/cn/lili/common/security/OperationalJudgment.java`

- `judgment(T)` :26 —— 默认字段 `memberId` / `storeId`；
- `judgment(T, buyerIdField, storeIdField)` :39 —— `switch (role)`：MANAGER 放行（:42）、MEMBER 比 `id`（:45）、STORE 比 `storeId`（:51）、其他抛 `USER_AUTHORITY_ERROR`（:57）。

调用示例：`manager-api/src/main/java/cn/lili/controller/seller/order/OrderStoreController.java:102`（订单详情 `judgment(orderService.getBySn(orderSn))`）。

同样 **必须显式调用**，没有 AOP 织入：`AfterSaleServiceImpl` 9 处、`OrderServiceImpl` 5 处、`OrderBuyerController` 5 处、`BillStoreController` 5 处……

### 6.3 无方法级注解

全库 `@PreAuthorize` = **0 处**。`@EnableMethodSecurity(prePostEnabled=true)`（`ManagerStoreSecurityConfig.java:29`）形同虚设 —— 授权完全落在两个 Filter 的 URL 通配上。

→ **一句话结论：这套系统没有"数据权限层"，只有"URL 权限层 + 一层层手写的 store_id 条件"。**

---

## 7. 商家账号体系

### 7.1 一个店铺有几种账号

数据模型是 **Member（登录凭证） + Clerk（店铺身份）** 的二元结构：

| 实体 | 表 | 关键字段（行号） |
|---|---|---|
| `Clerk` | `li_clerk` | `clerkName:34`、`memberId:37`、`storeId:40`、`departmentId:43`、`roleIds:46`（逗号串冗余）、`shopkeeper:49`（默认 false）、`isSuper:52`、`status:55` |
| `StoreClerkRole` | `li_clerk_role` | `clerkId:26`、`roleId:29`（**无 storeId**） |
| `StoreRole` | `li_store_role` | `name:25`、`storeId:28`（hidden）、`defaultRole:31`、`description:34` |
| `StoreMenu` | `li_store_menu` | `title:25`、`name:28`、`path:31`、`level:34`、`frontRoute:37`、`parentId:40`、`sortOrder:43`、`permission:46`（"权限URL，*号模糊匹配，逗号分割"）；**无 storeId** |
| `StoreMenuRole` | `li_store_menu_role` | `roleId:25`、`menuId:28`、`storeId:31`、`isSuper:34`（"是否拥有操作数据权限，为否则只有查看权限"） |
| `StoreDepartment` | `li_store_department` | `storeId:25`（hidden）、`title:29`、`parentId:33`、`sortOrder:36` |
| `StoreDepartmentRole` | `li_store_department_role` | `roleId:30`、`departmentId:33` |

实体目录：`framework/src/main/java/cn/lili/modules/member/entity/dos/`。

**只有两级身份**（不是三种独立账号类型）：

| 身份 | 判定 | 字段来源 |
|---|---|---|
| 店主（shopkeeper） | `shopkeeper == true` **且** `isSuper == true` | `Clerk(Store store)` 构造：`framework/.../member/entity/dos/Clerk.java:75-82`（`shopkeeper=true` + `isSuper=true` + `status=true`） |
| 超级管理员店员 | `shopkeeper == false` + `isSuper == true` | `ClerkServiceImpl.saveClerk` 从 `ClerkAddDTO.isSuper` 取值（:223） |
| 普通店员 | `shopkeeper == false` + `isSuper == false` + 若干 `StoreRole` | `ClerkServiceImpl.saveClerk:249-256` 批量写 `li_clerk_role` |

`isSuper` 的语义是 **"免鉴权"**，不是"某个角色"：Filter 里 `Boolean.FALSE.equals(isSuper)` 才走权限判定（`StoreAuthenticationFilter.java:153`）。所以 `isSuper=true` 的店员等价于全权。

### 7.2 开店时店主是怎么建出来的

`framework/src/main/java/cn/lili/modules/store/serviceimpl/StoreServiceImpl.java`

- `audit(id, passed)` :212 —— 审核通过时：
  - `member.setHaveStore(true)`（:221）、`member.setStoreId(id)`（:222，`Member.storeId` 位于 `framework/.../member/entity/dos/Member.java:85`）；
  - 构造 `ClerkAddDTO` 并 `setIsSuper(true)`（:227）、`setShopkeeper(true)`（:228）、`setStoreId(id)`（:229）→ `clerkService.saveClerk`（:230）。
- `applyFirstStep` :284 —— 商家自填公司信息：`getStoreByMember()`（:286），空则 `new Store(member)`（:293）+ `StoreDetail.storeId = store.getId()`（:297）。
- `disable(id)` :243 —— 关店时按 clerk 列表**逐个清 token**：`vagueDel(ACCESS_TOKEN.getPrefix(STORE, clerk.getMemberId()))`（:259）、`REFRESH_TOKEN` 同（:260）。

注意 :259-260 的 key = `getPrefix(STORE, memberId)`，与登录时 `ACCESS_TOKEN.getPrefix(role, id)`（`TokenUtil.java:45-46`，其中 STORE 的 `id` 就是 memberId）一致，能对得上。

### 7.3 店员的增删改：哪些地方做了租户校验

`framework/src/main/java/cn/lili/modules/member/serviceimpl/ClerkServiceImpl.java`（358 行）

| 方法 | 行 | storeId 校验 | 说明 |
|---|---|---|---|
| `clerkForPageByStore` | :63-71 | 用 **DTO 的 storeId**（:65） | 平台侧调用（`manager-api/.../manager/store/StoreManagerController.java:140`） |
| `clerkForPage` | :74-83 | `UserContext...getStoreId()`（:77） | 店铺侧 |
| `get(String id)` | :145-164 | **无** | `getById(id)` 后直接把 mobile 塞进 VO（:149）→ **IDOR 可读他店店员手机号** |
| `updateClerk` | :167-215 | 有（:176-178） | 店主禁改（:171-173）；`isSuper=true` 清空 roleIds（:179-181）；否则重建 `li_clerk_role`（:183-196）；部门存在性（:200-205）；清缓存（:210-211） |
| `saveClerk` | :220-259 | **storeId 来自 DTO**（`Clerk(ClerkAddDTO)` :63） | 重复店员判断：`temp != null && !temp.getStoreId().equals(dto.getStoreId())` → `CLERK_USER_ERROR`（:228-230）；`temp != null` → `CLERK_ALREADY_EXIT_ERROR`（:231-233）；角色数量校验 `storeRoleService.list(roles)`（:240-243，该 list 带 store_id 过滤，见 `StoreRoleServiceImpl.java:113-118`） |
| `getClerkByMemberId` | :262-264 | 无 | `getOne(eq("member_id", ...))` |
| `resetPassword` | :267-286 | 有（`:269` + 数量校验 :273-275） | 店主禁止重置（:280） |
| `deleteClerk` | :290-... | 有（:292-294 双过滤） | 禁删自己 / 禁删店主（:306、:310） |
| `checkClerk` | :320-... | 无 | `haveStore:325`、`disabled:329`、他店店员:334 |
| `disable(id,status)` | :346-355 | **无** | `getById` → 店主禁禁用（:352）→ `updateById`（:355）→ **可禁用他店店员**，且**不清该店员 token** |

Controller 层：`manager-api/src/main/java/cn/lili/controller/seller/permission/ClerkStoreController.java`

- `add` :83-127 —— 手机号查/建 Member（:93-110）、`setMemberId`（:112）、**`setShopkeeper(false)`**（:113）、**`setStoreId(当前 storeId)`**（:114）、`saveClerk`（:115）、`updateHaveShop(true, storeId, ids)`（:119）。角色数上限 10（:87-91）。
  → saveClerk 内部只信 DTO 的 storeId，**安全性完全靠 controller 这一行覆写**。
- `get` :66-72 -> `clerkService.get(id)`（无归属校验）；`disable` :139-147 -> `clerkService.disable`（无归属校验）。

### 7.4 店铺菜单/权限如何按角色下发

**下发接口**：`GET /store/menu/memberMenu`

`manager-api/src/main/java/cn/lili/controller/seller/permission/StoreMenuController.java:45-48`

```java
@GetMapping("/memberMenu")
public ResultMessage<List<StoreMenuVO>> memberMenu() {
    return ResultUtil.data(storeMenuService.findUserTree());
}
```

实现：`framework/src/main/java/cn/lili/modules/member/serviceimpl/StoreMenuServiceImpl.java:77-88`

```java
public List<StoreMenuVO> findUserTree() {                       // :77
    AuthUser authUser = Objects.requireNonNull(UserContext.getCurrentUser());
    if (Boolean.TRUE.equals(authUser.getIsSuper())) {
        return this.tree();                                     // :79-81  超管 → 全部菜单
    }
    Clerk clerk = clerkService.getOne(new LambdaQueryWrapper<Clerk>()
            .eq(Clerk::getMemberId, authUser.getId()));         // :83     一个会员一条店员记录
    List<StoreMenu> userMenus = this.findUserList(authUser.getId(), clerk.getId()); // :85
    return this.tree(userMenus);
}
```

- `findUserList` :90-96 —— 缓存 `STORE_USER_MENU + userId`，miss 时 `baseMapper.findByUserId(clerkId)`（:94）。
- `getUserRoleMenu(clerkId)` :116 —— 直调 mapper（带 `is_super` 的版本）。
- `tree()` :145 / 私有 `tree(List<StoreMenu>)` :161 —— 按 `level==0` 递归 `initChild`（:181）。

**另一侧**：`GET /store/menu/tree`（同 controller :39-42）返回**全量**菜单，不做角色过滤 —— 前端若用它渲染侧边栏就等于绕过权限（接口本身仍受 Filter 的 URL 权限约束）。

**平台维护店铺菜单模板**：`manager-api/src/main/java/cn/lili/controller/manager/permission/StoreMenuManagerController.java:30`（`/manager/permission/storeMenu`），增删改查 `li_store_menu` —— 也就是说**店铺能看到的菜单集合由平台统一定义，商户不能增删自己的菜单项**。

**角色-菜单绑定**：`manager-api/src/main/java/cn/lili/controller/seller/permission/StoreMenuRoleController.java`

- `GET /store/roleMenu/{roleId}` :33-36 → `storeMenuRoleService.findByRoleId(roleId)`
- `POST /store/roleMenu/{roleId}` :40-44 → `updateRoleMenu(roleId, roleMenus)`

实现 `framework/src/main/java/cn/lili/modules/member/serviceimpl/StoreMenuRoleServiceImpl.java`

```java
findByRoleId(roleId) { eq(StoreMenuRole::getRoleId, roleId) }       // :45-48  无 store_id 过滤
updateRoleMenu(roleId, roleMenus) {
    roleMenus.forEach(r -> r.setStoreId(当前 storeId));              // :66
    this.delete(roleId);                                            // :68  ← 按 role_id 全删，无 store_id
    this.saveBatch(roleMenus);                                      // :70
    ...vagueDel 两类缓存（:72-73）
}
delete(roleId) { eq("role_id", roleId) }                            // :80-87  无 store_id
```

→ **`GET/POST /store/roleMenu/{roleId}` 是纯粹的 roleId 直通**：拿到别家店铺的 roleId 就能读（:45）甚至覆写（:68 先删后插）对方的角色-菜单关系。这是本模型里最直接的跨租户越权面。

### 7.5 店铺角色/部门

- `framework/.../member/serviceimpl/StoreRoleServiceImpl.java`：`deleteRoles` 逐个校验 storeId（:67）；`update` 校验归属（:97）；`saveStoreRole` **强制覆盖 storeId**（:108）；`list(ids)` 带 `store_id` 过滤（:115）；**`getRolePage` :121-123 直接 `PageUtil.initWrapper(storeRole)`，不兜底** —— 依赖 `StoreRoleController.java:44` 先 `setStoreId`。
- `framework/.../member/serviceimpl/StoreDepartmentServiceImpl.java`：`deleteByIds` 带 store_id 过滤 + 数量校验（:47-52）；`update` 校验归属（:116-118）；`tree(...)` 只吃传入 wrapper（:64-84），由 `StoreDepartmentController` 决定是否加 store_id。

---

## 8. 平台管理员体系 vs 店铺体系：两套，只共享设计模式

| 维度 | 平台 | 商家 |
|---|---|---|
| 账号表 | `li_admin_user`（`framework/.../permission/entity/dos/AdminUser.java:19`） | `li_member` + `li_clerk` |
| 账号关键字段 | `isSuper:48`、`departmentId:57`、`roleIds:62`；**无 storeId** | `storeId:40`、`clerkId`、`shopkeeper:49`、`isSuper:52` |
| 角色表 | `li_role`（`Role.java:18`，`name:25`、`defaultRole:28`；**无 storeId**） | `li_store_role`（`StoreRole.java:19`，`storeId:28`） |
| 菜单表 | `li_menu` | `li_store_menu`（无 storeId，全局模板） |
| 角色-菜单 | `li_role_menu` | `li_store_menu_role`（多 storeId + is_super） |
| 用户-角色 | `li_user_role` | `li_clerk_role` |
| 部门 | `li_department` / `li_department_role` | `li_store_department` / `li_store_department_role` |
| 菜单 SQL | `MenuMapper.java:19,28` | `StoreMenuMapper.java:19,28` |
| 权限缓存前缀 | `PERMISSION_LIST.getPrefix(MANAGER)+adminUserId` | `PERMISSION_LIST.getPrefix(STORE)+memberId` |
| 菜单树缓存 | `USER_MENU.getPrefix(MANAGER)+adminUserId`，TTL 300s（`MenuServiceImpl.java:81`） | `STORE_USER_MENU.getPrefix()+memberId`，无 TTL（`StoreMenuRoleServiceImpl.java:57`） |
| 认证 Filter | `ManagerAuthenticationFilter` | `StoreAuthenticationFilter` |
| 登录入口 | `/manager/passport/user/login` | `/store/passport/login/userLogin` |

**结论**：两套表、两套 Filter、两套 token、两套菜单 —— 唯一的共性是把 `Role → Menu` 拆成"用户-角色 + 角色-菜单"两张关联表，并且都额外用"部门 → 角色"做第二通道（`MenuMapper.java:19` 的 `OR` 分支 / `StoreMenuMapper.java:19` 的 `OR` 分支）。

**没有任何一张表把平台管理员与店铺关联起来**（`AdminUser` 无 storeId，`li_role` 无 storeId）。平台要"以商户身份查看"只能靠 `StoreManagerController` 之类平台专属接口，走 `clerkForPageByStore(page, dto with storeId)`（`ClerkServiceImpl.java:63-71`）。

---

## 9. 二次开发评估：哪些天然支持，哪些会踩坑

### 9.1 天然支持的部分

1. **storeId 贯穿全链路**：token 里带（`AuthUser.java:61`）、filter 里带（`StoreAuthenticationFilter.java:113`）、业务层 67 处直接取用 —— 新增店铺侧接口只要照抄 `Objects.requireNonNull(UserContext.getCurrentUser()).getStoreId()` 就能拿到租户标识。
2. **三端 token 天然隔离**：Redis key 带 `UserEnums`（`CachePrefix.java:602-620`），同一自然人可同时是买家 + 某店店员，互不顶号。
3. **对象级校验有现成工具**：`OperationalJudgment.judgment(entity)`（:26）一行搞定"我的 / 不是我的"，且已按 MEMBER/STORE/MANAGER 分派。
4. **菜单模板与角色解耦**：`li_store_menu` 全局 + `li_store_menu_role(role_id, menu_id, store_id, is_super)` 按店铺落——多商户共用一套菜单定义，各自绑角色。
5. **开店流程完整**：申请（`StoreServiceImpl.applyFirstStep:284`）→ 审核（`audit:212`）→ 自动建店主 clerk（:225-230）→ 关店清 token（:257-261）。
6. **超级管理员旁路清晰**：`isSuper` 一条判断绕过全部 URL 权限（`ManagerAuthenticationFilter.java:119`、`StoreAuthenticationFilter.java:153`），商户店主不会被自己的角色配置锁死。

### 9.2 会踩的坑（按危害排序）

**P1 — 没有任何自动数据权限拦截，漏写一行就是越权（结构性问题）**
证据：`framework/src/main/java/cn/lili/mybatis/mybatisplus/MybatisPlusConfig.java:20-33`（只有分页拦截器）；全库 `@PreAuthorize` = 0 处；`OperationalJudgment` 需手动调用（112 处调用点即是 112 个"必须记得写"的地方）。
落地建议：给 `MybatisPlusConfig` 加 `TenantLineInnerInterceptor` + `ignoreTable` 白名单（li_menu / li_store_menu / li_dict 等平台级表），或在 `BaseEntity` 层统一注入 `store_id`，否则每加一个列表接口都是一次人工审计。

**P2 — "一个 Member 只能属于一个店铺"是硬假设，做多商户 SaaS 必炸**
- `StoreMenuServiceImpl.java:83` 用 `clerkService.getOne(eq(memberId))` —— 一个会员两条 clerk 记录时 `getOne` 直接抛 `TooManyResultsException`；
- `ClerkServiceImpl.java:262-264` `getClerkByMemberId` 同样 `getOne`；
- `ClerkServiceImpl.java:228-233` 重复店员直接拒绝（连"同店重复"和"跨店"都不区分，先比 storeId 再统一抛 `CLERK_ALREADY_EXIT_ERROR`）；
- `Member.java:85` 会员表上只有**单个** `storeId` 字段。
→ 想让"一个人代运营多家店"（代运营/连锁总部），必须改成 `member × store` 多对多，并给 AuthUser 加"当前店铺"切换能力（目前 `storeId` 是登录时写死进 JWT 的）。

**P3 — 店铺菜单是全局模板，商户无法自定义菜单与权限点**
- `StoreMenu` 无 `storeId`（`framework/.../member/entity/dos/StoreMenu.java`）；
- 只有平台能改：`manager-api/.../manager/permission/StoreMenuManagerController.java:30`；
- 店铺侧 `/store/menu` 只有两个只读接口（`StoreMenuController.java:39-48`）。
→ 需要"某商户独享功能模块 / 按套餐下发菜单"时，当前模型表达不了：要么改表加 storeId（模板继承机制全废），要么给每个商户建一套 role-menu 副本（菜单项仍共享）。另外 `StoreMenuServiceImpl.java:121` 的 `findByRoleIds` 用 `li_store_menu.role_id` 过滤，与 `li_store_menu_role` 关联表语义重复，看起来是历史残留列 —— 仓库 `DB/` 目录只有 7 个升级 SQL 与 README，**没有 li_store_menu 的建表语句可核对**，需连库确认该列是否还在。

**P4 — JWT 是全量快照：改权限不清缓存 / 不重新登录就不生效；降权后旧 token 仍全权**
- 快照点：`StoreTokenGenerate.java:80-83`（`isSuper`/`clerkId`/`storeId` 写进 claim），`TokenUtil.java:125`（`.claim("userContext", gson)`）。
- 鉴权直接读 token 里的 `isSuper`：`StoreAuthenticationFilter.java:153`。
→ 把某店员从 `isSuper=true` 改成 `false`（`ClerkServiceImpl.updateClerk:212`），**旧 token 在过期前仍然绕过全部权限判定**；同理把 clerk 移到另一个 storeId，旧 token 仍带老 storeId，业务层按老租户查数据。
→ 反过来，改了角色-菜单只 `vagueDel` 了缓存（`StoreMenuRoleServiceImpl.java:72-73`），权限列表会重算，这部分是对的。

**P5 — 店员禁用/删除不清 token**
`ClerkServiceImpl.disable(id,status)`（:346-355）只改 `status` 字段，没有 `vagueDel(ACCESS_TOKEN.getPrefix(STORE, memberId))`；对比关店流程 `StoreServiceImpl.disable:257-261` 是清了的。
→ 被禁用的店员在 token 过期前仍能调接口（`StoreTokenGenerate` 的 status 校验只在登录/续期时发生，`StoreTokenGenerate.java:63`）。

**P6 — 三个明确的 IDOR 点（已定位）**
1. `GET /store/clerk/{id}` → `ClerkServiceImpl.get(id):145-149` 只 `getById`，返回含手机号；
2. `PUT /store/clerk/enable/{clerkId}` → `ClerkServiceImpl.disable:346-355` 无 storeId 校验；
3. `GET|POST /store/roleMenu/{roleId}` → `StoreMenuRoleServiceImpl.findByRoleId:45-48` / `updateRoleMenu:64-70` / `delete:80-87` 全部只按 roleId 操作。
修复模板：把 `OperationalJudgment.judgment(...)` 或 `eq("store_id", 当前)` 前移到 service 入口，`StoreRoleServiceImpl.deleteRoles:61-70` 就是现成的正确写法。

**P7 — 平台 token 与店铺 token 不可互换（好事），但 `/manager/**` 的 `ignored` 判定在 Filter 内、`/store/**` 在 SecurityConfig 内（不一致）**
- Manager：`ManagerAuthenticationFilter.java:75-80` 自己在 Filter 里 `PatternMatchUtils.simpleMatch` 跳过 ignored；
- Store：`StoreAuthenticationFilter` 无此逻辑，靠 `ManagerStoreSecurityConfig.java:55` 的 `requestMatchers(ignored).permitAll()`。
→ 两边语义有细微差别（前者连 SecurityContext 都不建，后者建但无权限）。二次开发往 ignored 里加 URL 时，`/store/**` 的新路径必须同时确认能命中 `requestMatchers`（Ant 风格），否则会出现"放行了但 403 权限不足"。

**P8 — `commonSecurityFilterChain` 兜底 `permitAll`**
`ManagerStoreSecurityConfig.java:102-110`。当前 193 个 controller 全在 `/manager`(131) 或 `/store`(62) 前缀下，暂时安全。但任何新增 `/api/**`、`/open/**`、`/callback/**` 控制器都会**默认零认证**。

**P9 — storeId 被当成数字 ID 用**
`framework/src/main/java/cn/lili/modules/system/aspect/interceptor/SystemLogAspect.java:105`：
```java
systemLogVO.setStoreId(authUser.getRole().equals(UserEnums.STORE) ? Long.parseLong(authUser.getStoreId()) : -1);
```
→ 若二次开发把 storeId 换成非数字（UUID / 租户码），日志切面直接 `NumberFormatException`。

**P10 — 权限点靠字符串前缀匹配，新增接口必须手工登记**
权限判定是 `PatternMatchUtils` 风格的 URL 通配（`ManagerAuthenticationFilter.java:130-138`、`StoreAuthenticationFilter.java:168-185`），权限串来自 `li_store_menu.permission`（`StoreMenu.java:46`，逗号分割、`*` 通配）。
→ 新写一个 `/store/xxx/yyy` 接口后，必须去平台 `POST /manager/permission/storeMenu` 建菜单 + 给角色绑 `li_store_menu_role`，否则所有 `isSuper=false` 的店员一律 403。`initPermission` 里那几条硬编码（`StoreTokenGenerate.java:150`）是唯一不依赖菜单表的兜底，别指望它覆盖新接口。

**P11 — 明文凭据进仓库**
`manager-api/src/main/resources/application.yml`：redis `192.168.31.100:30379`（password: lilishop）、mysql `root/lilishop`。多租户改造时这类"全局单库单 Redis"前提也要一起动（`spring.datasource` 无动态数据源、无 sharding 配置）。

**P12 — im-api 全放行**
`im-api/src/main/java/cn/lili/security/ImSecurityConfig.java:31-33`：`/im/**`、`/seat/**`、`/store/seat/**`、`/manager/seat/**`、`/lili/webSocket/**` 全部 `permitAll`。多商户 IM 若按 storeId 隔离会话，鉴权得自己做在 handler 里（当前 Seat 体系是独立一套 `SEAT` 角色，见 `UserEnums.java:18`）。

### 9.3 改造优先级建议

| 优先级 | 动作 | 落点 |
|---|---|---|
| 1 | 引入 `TenantLineInnerInterceptor` 或统一 BaseMapper 拦截，杜绝漏写 | `framework/src/main/java/cn/lili/mybatis/mybatisplus/MybatisPlusConfig.java:20` |
| 2 | 补齐 P6 三处 IDOR | `ClerkServiceImpl.java:145/346`、`StoreMenuRoleServiceImpl.java:45/64/80` |
| 3 | token 加"版本号"，改权限/状态时 bump 版本使旧 token 失效 | `TokenUtil.java:125` + `ClerkServiceImpl.disable` |
| 4 | 若要多商户 SaaS：`li_clerk` 改 member×store 多对多，AuthUser 加 `currentStoreId` 切换 | `Clerk.java:37`、`AuthUser.java:61`、`StoreMenuServiceImpl.java:83` |
| 5 | 若要商户自定义菜单：`li_store_menu` 加 `store_id`（0=平台模板）+ 继承/覆盖规则 | `StoreMenu.java`、`StoreMenuManagerController.java:30` |

---

## 附录 A：核心类速查

| 关注点 | 类 | 路径 |
|---|---|---|
| 身份枚举 | `UserEnums` | `framework/src/main/java/cn/lili/common/security/enums/UserEnums.java` |
| 上下文 | `UserContext` | `framework/src/main/java/cn/lili/common/security/context/UserContext.java` |
| 用户载体 | `AuthUser` | `framework/src/main/java/cn/lili/common/security/AuthUser.java` |
| token | `TokenUtil` / `Token` / `AbstractTokenGenerate` | `framework/src/main/java/cn/lili/common/security/token/` |
| 对象级校验 | `OperationalJudgment` | `framework/src/main/java/cn/lili/common/security/OperationalJudgment.java` |
| 密码器 | `SecurityBean.passwordEncoder()` | `framework/src/main/java/cn/lili/common/security/SecurityBean.java:27-29`（全库唯一 BCrypt 实例来源；`AdminUserServiceImpl.java:130` 等处又各自 `new BCryptPasswordEncoder()`） |
| 三链配置 | `ManagerStoreSecurityConfig` | `manager-api/src/main/java/cn/lili/security/ManagerStoreSecurityConfig.java` |
| 平台 filter | `ManagerAuthenticationFilter` | `manager-api/src/main/java/cn/lili/security/ManagerAuthenticationFilter.java` |
| 商家 filter | `StoreAuthenticationFilter` | `manager-api/src/main/java/cn/lili/security/StoreAuthenticationFilter.java` |
| 平台 token | `ManagerTokenGenerate` | `framework/src/main/java/cn/lili/modules/system/token/ManagerTokenGenerate.java` |
| 商家 token | `StoreTokenGenerate` | `framework/src/main/java/cn/lili/modules/member/token/StoreTokenGenerate.java` |
| 商家菜单 SQL | `StoreMenuMapper` | `framework/src/main/java/cn/lili/modules/member/mapper/StoreMenuMapper.java` |
| 平台菜单 SQL | `MenuMapper` | `framework/src/main/java/cn/lili/modules/permission/mapper/MenuMapper.java` |

## 附录 B：本次分析的复核命令

```powershell
# 1. 确认没有数据权限拦截器
Select-String -Path .\framework\src\main\java\cn\lili\mybatis\mybatisplus\MybatisPlusConfig.java -Pattern "InnerInterceptor"

# 2. 全库统计手写 storeId 条件
Get-ChildItem -Recurse -File . -Filter *.java | Select-String "getCurrentUser\(\)\.getStoreId\(\)" | Measure-Object   # → 67

# 3. 全库确认无方法级授权注解
Get-ChildItem -Recurse -File . -Filter *.java | Select-String "@PreAuthorize" | Measure-Object                # → 0

# 4. 对象级校验调用点
Get-ChildItem -Recurse -File . -Filter *.java | Select-String "OperationalJudgment\.judgment" | Measure-Object # → 112

# 5. 三端 SecurityFilterChain
Get-ChildItem -Recurse -File . -Filter *.java | Select-String "securityMatcher"
```

## 附录 C：未覆盖 / 待验证

- `DB/` 目录只有 `README.md` + 7 个升级 SQL，**无全量 DDL**，因此 `li_store_menu` 是否残留 `role_id` 列（`StoreMenuServiceImpl.java:121` 依赖它）未能在仓库内核实，需连库 `SHOW COLUMNS FROM li_store_menu`。
- `framework/src/main/java/cn/lili/common/security/filter/XssFilter.java`、`XssHttpServletRequestWrapper.java`、`sensitive/*`、`SecretKeyUtil.java` 未逐行展开（与租户模型无直接关系）。
- 未做运行时验证（需 redis/mysql 环境，yml 指向 192.168.31.100）。
