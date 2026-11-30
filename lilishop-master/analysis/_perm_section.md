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
