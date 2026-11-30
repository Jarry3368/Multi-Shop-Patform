# -*- coding: utf-8 -*-
"""综合抛光修复 v2：评价 grade 枚举化 + 销量 30-200 + 店名自营 + 猜你喜欢换在售真实商品（文件传输版）"""
import json, random, subprocess

random.seed(77)

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore')

# ---------- 1. 简单 UPDATE 直接远端执行 ----------
UPDATES = [
    "UPDATE li_member_evaluation SET grade='GOOD' WHERE id>=7500000000000000000;",
    "UPDATE li_goods SET buy_count=FLOOR(30+RAND()*170) WHERE delete_flag=b'0';",
    "UPDATE li_goods_sku SET buy_count=FLOOR(30+RAND()*170) WHERE delete_flag=0;",
    "UPDATE li_store SET store_name='自营店' WHERE id='1376369067769724928';",
    "UPDATE li_goods SET store_name='自营店' WHERE delete_flag=b'0';",
    "UPDATE li_goods_sku SET store_name='自营店' WHERE delete_flag=0;",
    "UPDATE li_member_evaluation SET store_name='自营店' WHERE id>=7500000000000000000;",
]
for u in UPDATES:
    sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
        f"/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop -e \"{u}\""])
print("1) grade/销量/店名 已更新")

# ---------- 2. 拉取装修 JSON + 在售商品清单 ----------
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_goods.sql", "w", encoding="utf-8").write(
    "SELECT g.id, g.goods_name, g.price, g.thumbnail, MIN(s.id) AS sku_id FROM li_goods g "
    "JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 "
    "WHERE g.delete_flag=b'0' AND g.market_enable='UPPER' AND g.auth_flag='PASS' AND g.quantity>0 AND g.thumbnail LIKE '%r%_%' "
    "GROUP BY g.id, g.goods_name, g.price, g.thumbnail ORDER BY RAND() LIMIT 15;\n")
sh(['scp', '-q', '-P', '22', 'ubuntu@43.129.229.166:/tmp/none', 'ubuntu@43.129.229.166:/dev/null'])  # noop keep ssh warm
subprocess.run(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
                "sudo cp /www/lilishop/release/_q_page.sql /tmp 2>/dev/null; true"], capture_output=True)
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page.sql', 'ubuntu@43.129.229.166:/tmp/q_page.sql'])
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_goods.sql', 'ubuntu@43.129.229.166:/tmp/q_goods.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_page.sql"]).strip()
raw_goods = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
                "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_goods.sql"]).strip()

page = json.loads(raw_page)

picks = []
for line in raw_goods.split("\n"):
    p = line.split("\t")
    if len(p) >= 5 and p[3] != "NULL" and p[3]:
        picks.append({"goodsId": p[0], "skuId": p[4], "goodsName": p[1], "price": float(p[2]), "thumbnail": p[3]})
print(f"在售候选: {len(picks)}")

def walk(node, fn):
    if isinstance(node, dict):
        fn(node)
        for v in node.values():
            walk(v, fn)
    elif isinstance(node, list):
        for v in node:
            walk(v, fn)

state = {"n": 0}
def fix_feed(node):
    if isinstance(node, dict) and node.get("type") == "recommendFeed":
        goods = (node.get("options") or {}).get("goods")
        if isinstance(goods, list) and len(goods) > 0:
            for gi, item in enumerate(goods):
                src = picks[gi % len(picks)]
                item["goodsId"] = src["goodsId"]
                item["id"] = src["skuId"]
                item["goodsName"] = src["goodsName"]
                item["price"] = src["price"]
                item["originalPrice"] = round(src["price"] * 1.25, 2)
                item["thumbnail"] = src["thumbnail"]
            state["n"] = len(goods)
walk(page, fix_feed)
print(f"猜你喜欢替换: {state['n']} 条")

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_page.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n".encode("utf-8").decode("utf-8"))
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_page.sql', 'ubuntu@43.129.229.166:/tmp/u_page.sql'])
sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
    "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 < /tmp/u_page.sql"])
print("2) 装修猜你喜欢已替换为在售真实商品")
