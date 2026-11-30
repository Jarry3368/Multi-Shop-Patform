# -*- coding: utf-8 -*-
"""footer 链接指到真实文章详情：关于我们→1427235479678693377，证照信息→1371992635077558272"""
import json, subprocess

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q3.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q3.sql', 'ubuntu@43.129.229.166:/tmp/q3.sql'])
raw = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
    "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q3.sql"]).strip()
page = json.loads(raw)

found = {"n": 0}
def walk(node):
    if isinstance(node, dict):
        # footerNav 组件的 links 数组
        links = node.get("links")
        if isinstance(links, list):
            changed = False
            for li in links:
                if not isinstance(li, dict):
                    continue
                text = str(li.get("text") or "")
                if text == "关于我们":
                    li["url"] = "/article/detail?id=1427235479678693377"
                    changed = True
                elif text in ("隐私政策", "证照信息") or "隐私" in text:
                    li["text"] = "证照信息"
                    li["url"] = "/article/detail?id=1371992635077558272"
                    changed = True
            if changed:
                found["n"] += 1
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)
walk(page)
print(f"footer 链接修改处: {found['n']}")

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_footer.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
