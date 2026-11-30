# -*- coding: utf-8 -*-
import re, json, sys, glob, os
sys.stdout.reconfigure(encoding="utf-8")
BASE = r"E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\lilishop-master\DB\升级sql"
ents = json.load(open(r"E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\analysis\_entities.json", encoding="utf-8"))
by = {e["table"]: e for e in ents if e["table"]}


def snake(n):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()


for p in sorted(glob.glob(BASE + r"\*.sql")):
    t = open(p, encoding="utf-8", errors="replace").read()
    print("#####", os.path.basename(p))
    for m in re.finditer(r"(?is)create\s+table\s+(?:if\s+not\s+exists\s+)?`?(\w+)`?\s*\((.*?)\)\s*engine", t):
        tb, body = m.group(1), m.group(2)
        cols = [c for c in re.findall(r"(?m)^\s*`?(\w+)`?\s+[a-zA-Z]", body)
                if c.upper() not in ("PRIMARY", "UNIQUE", "KEY", "INDEX", "CONSTRAINT", "FULLTEXT")]
        e = by.get(tb)
        if not e:
            print(f"  {tb}: NO ENTITY cols={len(cols)}")
            continue
        ec = {snake(c) for c in e["all_columns"]}
        if e["extends"] in ("BaseEntity", "BaseTenantEntity"):
            ec |= {"id", "create_by", "create_time", "update_by", "update_time", "delete_flag"}
        elif e["extends"] == "BaseIdEntity":
            ec |= {"id"}
        only_sql = sorted(set(cols) - ec)
        only_ent = sorted(ec - set(cols))
        flag = "" if not (only_sql or only_ent) else "  <<< DIFF"
        print(f"  {tb}: sql={len(cols)} ent={len(ec)}{flag}")
        if only_sql:
            print("     sql-only:", ", ".join(only_sql))
        if only_ent:
            print("     ent-only:", ", ".join(only_ent))
