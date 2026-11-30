# -*- coding: utf-8 -*-
import os, re, json, sys

ROOT = r"E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\lilishop-master"
MOD = os.path.join(ROOT, "framework", "src", "main", "java", "cn", "lili", "modules")

BASE = {
    "BaseEntity": [
        ("id", "String", True, False, "唯一标识"),
        ("createBy", "String", False, False, "创建者"),
        ("createTime", "Date", False, True, "创建时间"),
        ("updateBy", "String", False, False, "更新者"),
        ("updateTime", "Date", False, True, "更新时间"),
        ("deleteFlag", "Boolean", False, False, "删除标志"),
    ],
    "BaseIdEntity": [("id", "String", True, False)],
    "BaseTenantEntity": None,  # extends BaseEntity + tenantId
}

field_re = re.compile(r"^\s*private\s+(?!static)([A-Za-z_][\w<>,\.\[\]\s]*?)\s+([A-Za-z_]\w*)\s*(?:=[^;]*)?;\s*$")
TIME_TYPES = ("Date", "LocalDateTime", "LocalDate", "LocalTime", "Timestamp")

def parse_file(path):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    text = "\n".join(lines)
    tn = re.search(r'@TableName\(\s*(?:value\s*=\s*)?"([^"]+)"', text)
    cm = re.search(r'public\s+class\s+(\w+)', text)
    ex = re.search(r'public\s+class\s+\w+[^{]*?extends\s+([\w<>,\. ]+?)[\s{]', text, re.S)
    cls = cm.group(1) if cm else os.path.basename(path)[:-5]
    ext = ex.group(1).strip() if ex else ""
    fields = []
    pending = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("@"):
            pending.append(s)
            continue
        m = field_re.match(ln)
        if m:
            ftype = " ".join(m.group(1).split())
            fname = m.group(2)
            ann = " ".join(pending)
            pending = []
            exist_false = bool(re.search(r'exist\s*=\s*false', ann))
            pk = "@TableId" in ann or "TableId" in ann
            desc = re.search(r'description\s*=\s*"([^"]*)"', ann)
            fields.append({
                "name": fname, "type": ftype, "pk": pk,
                "exist": not exist_false,
                "time": any(t in ftype for t in TIME_TYPES),
                "desc": desc.group(1) if desc else "",
            })
            continue
        if s == "" or s.startswith("//") or s.startswith("*") or s.startswith("/*"):
            continue
        pending = []
    return {
        "file": os.path.relpath(path, MOD),
        "module": os.path.relpath(path, MOD).split(os.sep)[0],
        "class": cls, "table": tn.group(1) if tn else None,
        "extends": ext, "fields": fields,
    }

items = []
for dirpath, dirnames, filenames in os.walk(MOD):
    if not dirpath.replace("/", "\\").endswith(os.path.join("entity", "dos")):
        continue
    for fn in filenames:
        if fn.endswith(".java"):
            items.append(parse_file(os.path.join(dirpath, fn)))

by_class = {it["class"]: it for it in items}

def resolve(it, seen=None):
    """return ordered list of (name,type,pk,time,desc,owner) including inherited"""
    seen = seen or set()
    if it["class"] in seen:
        return []
    seen.add(it["class"])
    out = []
    ext = it["extends"]
    base = ext.split("<")[0].split(".")[-1].strip()
    if base:
        if base in by_class:
            out += resolve(by_class[base], seen)
        elif base == "BaseTenantEntity":
            out += BASE["BaseEntity"]
            out.append(("tenantId", "String", False, False, "租户id", "BaseTenantEntity"))
        elif base in BASE and BASE[base]:
            for f in BASE[base]:
                out.append((f[0], f[1], f[2], f[3], "", base))
    for f in it["fields"]:
        out.append((f["name"], f["type"], f["pk"], f["time"], f["desc"], it["class"]))
    # dedupe by name keeping first (parent wins for overrides is wrong; child should win)
    d = {}
    order = []
    for f in out:
        if f[0] in d:
            d[f[0]] = f  # child overrides
        else:
            d[f[0]] = f
            order.append(f[0])
    return [d[n] for n in order]

result = []
for it in items:
    fs = [f for f in resolve(it) if f[0] not in ("serialVersionUID",)]
    # drop exist=false for column count but keep record
    cols = [f for f in fs if not (f[0] in [x["name"] for x in it["fields"] if not x["exist"]])]
    result.append({
        "module": it["module"], "file": it["file"], "class": it["class"],
        "table": it["table"], "extends": it["extends"],
        "fields": [{"name": f[0], "type": f[1], "pk": f[2], "time": f[3], "desc": f[4]} for f in fs],
        "all_columns": [f["name"] for f in it["fields"] if f["exist"]],
    })

with open(os.path.join(os.path.dirname(__file__), "_entities.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)

# ---- summary printing ----
from collections import defaultdict
mods = defaultdict(list)
for r in result:
    mods[r["module"]].append(r)
print("TOTAL FILES:", len(result))
print("NO @TableName:", [(r["module"], r["class"]) for r in result if not r["table"]])
print("DUP TABLE:", )
seen = {}
for r in result:
    if r["table"]:
        seen.setdefault(r["table"], []).append(r["class"])
print({k: v for k, v in seen.items() if len(v) > 1})
print("UNIQUE TABLES:", len(seen))
for m in sorted(mods):
    print(f"== {m} ({len(mods[m])}) :: " + ", ".join(f"{r['table'] or 'NO_TN:'+r['class']}" for r in mods[m]))
print("---- extends values:", sorted({r["extends"] for r in result}))
