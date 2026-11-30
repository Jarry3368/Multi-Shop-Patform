# -*- coding: utf-8 -*-
"""lilishop 4.3 数据库结构分析报告生成器（只读源码，输出 md）"""
import os, re, json, sys
from collections import defaultdict, OrderedDict

ROOT = r"E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\lilishop-master"
MOD = os.path.join(ROOT, "framework", "src", "main", "java", "cn", "lili", "modules")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db-schema.md")
sys.stdout.reconfigure(encoding="utf-8")

BASE_FIELDS = {
    "BaseEntity": [
        ("id", "String", True, False, None),
        ("createBy", "String", False, False, None),
        ("createTime", "Date", False, True, None),
        ("updateBy", "String", False, False, None),
        ("updateTime", "Date", False, True, None),
        ("deleteFlag", "Boolean", False, False, None),
    ],
    "BaseIdEntity": [("id", "String", True, False, None)],
}

field_re = re.compile(r"^\s*private\s+(?!static)([A-Za-z_][\w<>,\.\[\]\s]*?)\s+([A-Za-z_]\w*)\s*(?:=[^;]*)?;\s*$")
TIME_TYPES = ("Date", "LocalDateTime", "LocalDate", "LocalTime", "Timestamp")


def parse_file(path):
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    text = "\n".join(lines)
    tn = re.search(r'@TableName\(\s*(?:value\s*=\s*)?"([^"]+)"', text)
    cls = (re.search(r"public\s+class\s+(\w+)", text) or [None, os.path.basename(path)[:-5]])[1]
    ex = re.search(r"public\s+class\s+\w+[^{]*?extends\s+([\w<>,\. ]+?)[\s{]", text, re.S)
    fields, pending = [], []
    for ln in lines:
        s = ln.strip()
        if s.startswith("@"):
            pending.append(s)
            continue
        m = field_re.match(ln)
        if m:
            ftype = " ".join(m.group(1).split())
            ann = " ".join(pending)
            pending = []
            tf = re.search(r'@TableField\(\s*(?:value\s*=\s*)?"([^"]+)"', ann)
            fields.append({
                "name": m.group(2), "type": ftype,
                "pk": "@TableId" in ann,
                "exist": not re.search(r"exist\s*=\s*false", ann),
                "time": any(t in ftype for t in TIME_TYPES),
                "col": tf.group(1) if tf else None,
                "desc": (re.search(r'description\s*=\s*"([^"]*)"', ann) or [None, ""])[1],
            })
            continue
        if s and not (s.startswith("//") or s.startswith("*") or s.startswith("/*")):
            pending = []
    return {"file": os.path.relpath(path, MOD), "module": os.path.relpath(path, MOD).split(os.sep)[0],
            "class": cls, "table": tn.group(1) if tn else None,
            "extends": ex.group(1).strip() if ex else "", "fields": fields}


items = []
for dirpath, _, filenames in os.walk(MOD):
    if dirpath.replace("/", "\\").endswith(os.path.join("entity", "dos")):
        for fn in filenames:
            if fn.endswith(".java"):
                items.append(parse_file(os.path.join(dirpath, fn)))
by_class = {it["class"]: it for it in items}


def resolve(it, seen=frozenset()):
    if it["class"] in seen:
        return []
    seen = seen | {it["class"]}
    out = []
    base = it["extends"].split("<")[0].split(".")[-1].strip()
    if base in by_class:
        out += resolve(by_class[base], seen)
    elif base == "BaseTenantEntity":
        out += BASE_FIELDS["BaseEntity"] + [("tenantId", "String", False, False, None)]
    elif base in BASE_FIELDS:
        out += BASE_FIELDS[base]
    out += [(f["name"], f["type"], f["pk"], f["time"], f["col"]) for f in it["fields"] if f["exist"]]
    d, order = {}, []
    for f in out:
        if f[0] not in d:
            order.append(f[0])
        d[f[0]] = f
    return [d[n] for n in order]


tables = []
for it in items:
    if not it["table"]:
        continue
    cols = resolve(it)
    tables.append({"module": it["module"], "table": it["table"], "class": it["class"],
                   "extends": it["extends"] or "-", "file": it["file"],
                   "fields": [{"name": f[0], "type": f[1], "pk": f[2], "time": f[3], "col": f[4]} for f in cols]})

tables.sort(key=lambda t: (t["module"], t["table"]))
non_tables = [it for it in items if not it["table"]]

MODULE_CN = OrderedDict([
    ("goods", "商品"), ("order", "订单/售后"), ("member", "会员/店铺员工"), ("store", "店铺"),
    ("finance", "财务"), ("promotion", "营销"), ("distribution", "分销"), ("payment", "支付"),
    ("permission", "平台权限"), ("system", "系统"), ("statistics", "统计"), ("appointment", "预约服务"),
    ("live", "直播"), ("im", "客服/IM"), ("message", "消息"), ("page", "页面/内容"), ("search", "搜索"),
    ("sms", "短信"), ("verification", "核销"), ("wallet", "钱包"), ("wechat", "微信"),
    ("wxchannels", "视频号"), ("procurement", "采购/库存"), ("file", "文件"), ("logistics", "物流"),
    ("connect", "连接器"),
])

by_module = defaultdict(list)
for t in tables:
    by_module[t["module"]].append(t)

store_tables = [t for t in tables if any(f["name"] == "storeId" or f["col"] == "store_id" for f in t["fields"])]
no_time = [t for t in tables if not any(f["time"] for f in t["fields"])]
aliases = [(t["table"], f["name"], f["col"]) for t in tables for f in t["fields"] if f["col"]]
base_id_only = [t for t in tables if t["extends"] == "BaseIdEntity"]


def fm(t):
    """字段单元格"""
    out = []
    for f in t["fields"]:
        n = ("**%s**" % f["name"]) if f["pk"] else (("⏱" + f["name"]) if f["time"] else f["name"])
        if f["col"]:
            n += "→" + f["col"]
        out.append(n)
    return "、".join(out)


# ---------------- 生成 ----------------
L = []
w = L.append

w("# lilishop 4.3 数据库结构分析（实体反推）\n")
w("> 数据来源：`framework/src/main/java/cn/lili/modules/**/entity/dos/*.java` 的 `@TableName` / `@TableField` 注解 + 字段声明；")
w("> 仓库内无基础 DDL（`DB/README.md` 指向 gitee docker 仓库），因此本文档中的表结构 = 实体反推结果，不是 MySQL 实际结构。")
w("> 增量脚本单独在第 6 节对照。生成时间基线：源码 master 分支快照（含 2026-08 的订单发货改造）。\n")

w("## 1. 统计口径\n")
w("| 项 | 值 |")
w("| --- | --- |")
w("| 扫描的实体文件 | %d 个（`*/entity/dos/*.java`） |" % len(items))
w("| 有 `@TableName` 的实体 | %d 个 |" % len(tables))
w("| 无 `@TableName` 的类 | %d 个（见第 7 节，均非数据库表） |" % len(non_tables))
w("| 推断表总数 | **%d** 张 |" % len(tables))
w("| 覆盖业务模块 | %d 个目录有表 |" % len(by_module))
w("| 含 `store_id` 字段的表 | **%d** 张 |" % len(store_tables))
w("| 字段全部无时间类型的表 | %d 张 |" % len(no_time))
w("| 用 `@TableField` 改写物理列名的字段 | %d 个 |" % len(aliases))
w("")

w("### 1.1 父类字段（继承自 `cn.lili.mybatis`）\n")
w("| 父类 | 字段 | 说明 |")
w("| --- | --- | --- |")
w("| `BaseEntity` | `id`(PK)、`createBy`、`createTime`⏱、`updateBy`、`updateTime`⏱、`deleteFlag` | 全量审计字段；`deleteFlag` 由 MyBatis-Plus 逻辑删除接管（`bit(1)`） |")
w("| `BaseIdEntity` | `id`(PK) | 仅主键，用于统计/关联表（如 `li_clerk_role`、`li_user_role`、`li_s_platform_view_data`） |")
w("| `BaseTenantEntity` | `BaseEntity` 全部 + `tenantId` | 多租户扩展位；本次扫描**没有任何实体继承它**（`tenant_id` 列目前是死设计） |")
w("")
w("约定：下文表格里 `**粗体**` = 主键，`⏱` = 时间字段，`a→b` = `@TableField(\"b\")` 映射到物理列 `b`（MyBatis-Plus 驼峰转下划线的例外）。\n")

w("## 2. 模块分布\n")
w("| 模块目录 | 中文 | 表数 |")
w("| --- | --- | --- |")
mod_order = sorted(by_module, key=lambda m: (-len(by_module[m]), m))
for m in mod_order:
    w("| `%s` | %s | %d |" % (m, MODULE_CN.get(m, "-"), len(by_module[m])))
w("| **合计** | | **%d** |" % len(tables))
w("")

w("## 3. 多商户隔离：`store_id` 表清单\n")
w("%d 张表带 `store_id`（`storeId` 字段或 `@TableField(\"store_id\")`）。语义三种：\n" % len(store_tables))
w("- **数据归属**：行属于某店，查询必须带 `store_id` 条件（goods/order/promotion 等主体）。")
w("- **平台行**：`store_id = 0`（营销域约定，见 `BasePromotions.storeId` 注释「如果是平台，这个值为 0」）或 `-1`（`li_s_platform_view_data` 默认 `-1`）。")
w("- **隔离键兼路由键**：`li_clerk` / `li_store_role` 等既是归属也是权限判定入口。\n")

w("| 模块 | 表 | 类 |")
w("| --- | --- | --- |")
for t in sorted(store_tables, key=lambda x: (x["module"], x["table"])):
    w("| %s | `%s` | %s |" % (t["module"], t["table"], t["class"]))
w("")
w("注：`li_seckill` 用的是复数键 `storeIds`（参与店铺集合），不是 `store_id`，未计入上表；`Distribution`/`DistributionCustomerRelation` 等分销主体表**不带** `store_id`（分销是平台级）。\n")

w("## 4. 店铺维度账号权限表族\n")
w(open(os.path.join(os.path.dirname(__file__), "_perm_section.md"), encoding="utf-8").read())
w("")

w("## 5. 分模块表结构\n")
w("字段按「父类在前、自身在后」顺序列出。\n")
for m in mod_order:
    w("### 5.%d `%s`（%s，%d 张）\n" % (mod_order.index(m) + 1, m, MODULE_CN.get(m, "-"), len(by_module[m])))
    w("| 表名 | 实体类 | 字段数 | 字段（`**PK**`、`⏱时间`、`→物理列`） |")
    w("| --- | --- | --- | --- |")
    for t in by_module[m]:
        w("| `%s` | %s | %d | %s |" % (t["table"], t["class"], len(t["fields"]), fm(t)))
    w("")

w("## 6. 增量 SQL 脚本分析（`DB/升级sql/`）\n")
w(open(os.path.join(os.path.dirname(__file__), "_sql_section.md"), encoding="utf-8").read())
w("")

w("## 7. 非表类与一致性问题\n")
w("### 7.1 在 `entity/dos` 下但没有 `@TableName` 的类\n")
w("| 类 | 模块 | 性质 |")
w("| --- | --- | --- |")
w("| `BasePromotions` | promotion | 抽象基类（`Coupon`/`Seckill`/`Pintuan` 等继承，`storeId`/`storeName`/`promotionName`/`startTime`/`endTime`/`scopeType`/`scopeId` 来自这里），自身不落表 |")
w("| `GoodsIndex` | search | Elasticsearch 文档模型（`implements Serializable`，无注解），字段如 `goodsId`/`storeId`/`skuId` 走 ES 索引 `goods` |")
w("| `GoodsRelatedInfo` | search | 搜索聚合结果的 POJO（`categories`/`brands`/`paramOptions`），不落库 |")
w("| `GoodsSearchAttribute` | search | 商品属性值对象（`type`/`nameId`/`valueId`/`sort`），不落库 |")
w("")
w("### 7.2 命名与结构上的坑\n")
w("- `li_s_platform_view_data`（`PlatformViewData`）：唯一带 `li_s_` 前缀的表，且 `storeId` 默认 `-1` 表示平台流量，与营销域 `0` 的约定不一致。")
w("- 类名与表名不同名：`StoreClerkRole` → `li_clerk_role`、`StoreDepartmentRole` → `li_store_department_role`、`Clerk` → `li_clerk`。按类名 grep 表名会漏。")
w("- `li_clerk.roleIds` / `li_admin_user.roleIds` 是逗号串**冗余**列，真实授权在 `li_clerk_role` / `li_user_role` 关联表，两处可能不一致（`StoreRoleServiceImpl` 同时维护）。")
w("- %d 张表只有 `id` 没有审计列（`BaseIdEntity`）：%s。" % (len(base_id_only), "、".join("`%s`" % t["table"] for t in base_id_only)))
w("- %d 张表无任何时间字段（纯关联/配置表）：%s。" % (len(no_time), "、".join("`%s`" % t["table"] for t in no_time)))
if aliases:
    w("- `@TableField` 显式列名共 %d 处，说明「字段名=列名」的假设不成立，取数必须看别名：" % len(aliases))
    for tb, fn, cn in aliases:
        w("  - `%s`.`%s` → `%s`" % (tb, fn, cn))
w("")
w("### 7.3 表在 SQL 里但无实体（或反之）\n")
w("- `li_distribution_stats_daily_distributor`：`distribution_v2.sql:368-393` 建表（20 列，按 `stat_date + distributor_id` 唯一，日维度分销统计快照，注释明确「由日结任务幂等写入」），Java 侧**无实体** → 只能走原生 SQL 读写，MyBatis-Plus 的通用 Mapper 用不上。")
w("- `li_distribution_grade.is_default`（SQL 有列、`DistributionGrade` 无字段）：实体缺字段意味着「默认等级」既读不出也改不了，升级条件里若依赖它必然取到库默认值。")
w("- **乐观锁空转**：`li_distribution.version`、`li_distribution_cash.version`、`li_distribution_customer_relation.version` 三处 SQL 都建了 `version` 列，但对应实体既无 `version` 字段也无 `@Version` 注解 → MyBatis-Plus `OptimisticLockerInnerInterceptor` 不接管，并发扣佣金/改关系时是纯「后写覆盖」。")
w("- `BasePromotions` 的字段（`storeId`、`storeName`、`scopeType`…）在每张营销表里物理重复，属于继承复用，不是冗余设计错误。")
w("")

open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("written", OUT, len("\n".join(L)), "chars")
print("tables", len(tables), "store", len(store_tables), "no_time", len(no_time), "aliases", len(aliases))
print("modules", {m: len(v) for m, v in by_module.items()})
