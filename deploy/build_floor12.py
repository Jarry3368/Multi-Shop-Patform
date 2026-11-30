# -*- coding: utf-8 -*-
"""goodsList 组件无条件重建为 12 条真实在售商品"""
import json, subprocess

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

# 在售商品池
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q6.sql", "w", encoding="utf-8").write(
    "SELECT g.id, g.goods_name, g.price, g.thumbnail, MIN(s.id) FROM li_goods g "
    "JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 "
    "WHERE g.delete_flag=b'0' AND g.market_enable='UPPER' AND g.auth_flag='PASS' AND g.quantity>0 AND g.thumbnail LIKE '%r%_%' "
    "GROUP BY g.id, g.goods_name, g.price, g.thumbnail;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q6.sql', 'ubuntu@43.129.229.166:/tmp/q6.sql'])
raw_pool = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q6.sql"]).strip()

pool = []
for line in raw_pool.split("\n"):
    p = line.split("\t")
    if len(p) >= 5 and p[3] and "NULL" not in p[3]:
        pool.append({"skuId": p[4], "goodsId": p[0], "goodsName": p[1], "price": float(p[2]), "thumbnail": p[3]})
print(f"在售商品池: {len(pool)}")

# 指定 12 个商品名（优先精确/前缀匹配，池内没有则顺序补足）
PICK = ["云南小黄姜", "水果黄瓜", "赣南脐橙", "红颜草莓", "黑猪五花肉", "谷饲原切牛排",
        "三文鱼刺身段", "厄瓜多尔白虾", "五常长粒香米", "牛油火锅底料", "每日坚果混合装", "老坛酸菜鱼"]

pool_by_name = {p["goodsName"]: p for p in pool}
picks = []
used_gids = set()
for n in PICK:
    hit = None
    for gn, p in pool_by_name.items():
        if gn.startswith(n[:4]) or n[:4] in gn:
            if p["goodsId"] not in used_gids:
                hit = p
                break
    if hit:
        picks.append(hit)
        used_gids.add(hit["goodsId"])
# 不足 12 则从池内补（未使用的）
for p in pool:
    if len(picks) >= 12:
        break
    if p["goodsId"] not in used_gids:
        picks.append(p)
        used_gids.add(p["goodsId"])
picks = picks[:12]
print(f"挑选: {[p['goodsName'][:12] for p in picks]}")

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page6.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page6.sql', 'ubuntu@43.129.229.166:/tmp/q_page6.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_page6.sql"]).strip()
page = json.loads(raw_page)

stats = {"n": 0}
def walk(node):
    if isinstance(node, dict):
        # 按 type=goodsList 精确定位（无条件重建）
        if node.get("type") == "goodsList":
            opts = node.get("options") or {}
            new_arr = []
            for gi in range(12):
                src = picks[gi % len(picks)]
                new_arr.append({
                    "id": src["skuId"], "goodsId": src["goodsId"],
                    "goodsName": src["goodsName"],
                    "price": str(src["price"]), "originalPrice": str(round(src["price"] * 1.25, 2)),
                    "thumbnail": src["thumbnail"],
                })
            opts["goods"] = new_arr
            opts["goodsCount"] = 12
            stats["n"] += 12
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)
walk(page)
print(f"重建: {stats['n']} 条")

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_rf12.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
print("SQL 已生成: _rf12.sql")
