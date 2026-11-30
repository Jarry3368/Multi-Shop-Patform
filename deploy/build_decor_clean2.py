# -*- coding: utf-8 -*-
"""装修清洗 v4：精确按组件类型替换所有演示 goods 数组（goodsList/recommendFeed 等全部组件）"""
import json, subprocess

CDN = "https://api.petsx.uk/files/goods"

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

# ---------- 拉装修 JSON ----------
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page.sql', 'ubuntu@43.129.229.166:/tmp/q_page.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_page.sql"]).strip()
page = json.loads(raw_page)

# ---------- 在售商品池（含真实 skuId，可点击进详情） ----------
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_pool.sql", "w", encoding="utf-8").write(
    "SELECT g.id, g.goods_name, g.price, g.thumbnail, MIN(s.id) FROM li_goods g "
    "JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 "
    "WHERE g.delete_flag=b'0' AND g.market_enable='UPPER' AND g.auth_flag='PASS' AND g.quantity>0 AND g.thumbnail LIKE '%r%_%' "
    "GROUP BY g.id, g.goods_name, g.price, g.thumbnail LIMIT 40;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_pool.sql', 'ubuntu@43.129.229.166:/tmp/q_pool.sql'])
raw_pool = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_pool.sql"]).strip()

pool = []
for line in raw_pool.split("\n"):
    p = line.split("\t")
    if len(p) >= 5 and p[3] and "NULL" not in p[3]:
        pool.append({"id": p[4], "goodsId": p[0], "goodsName": p[1], "price": float(p[2]), "thumbnail": p[3]})
print(f"在售商品池: {len(pool)}")

pool_idx = [0]
def next_pool():
    p = pool[pool_idx[0] % len(pool)]
    pool_idx[0] += 1
    return p

stats = {"components": 0, "items": 0}
def walk(node):
    if isinstance(node, dict):
        opts = node.get("options")
        if isinstance(opts, dict):
            goods = opts.get("goods")
            if isinstance(goods, list) and len(goods) > 0:
                first = str(goods[0].get("goodsName") or "")
                if any(h in first for h in ["旗舰 5G", "蓝牙耳机", "笔记本", "智能手表", "精华露", "咖啡机", "跑步鞋", "加湿器", "太阳镜"]):
                    new_arr = []
                    for _ in goods:
                        src = next_pool()
                        new_arr.append({
                            "id": src["id"], "goodsId": src["goodsId"],
                            "goodsName": src["goodsName"],
                            "price": str(src["price"]), "originalPrice": str(round(src["price"] * 1.25, 2)),
                            "thumbnail": src["thumbnail"],
                        })
                    opts["goods"] = new_arr
                    stats["components"] += 1
                    stats["items"] += len(new_arr)
                    print(f"  替换组件: {node.get('name') or node.get('type')} ({len(new_arr)} 条)")
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)

walk(page)
print(f"替换统计: {stats['components']} 个组件 / {stats['items']} 条")

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_page3.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
print("UPDATE 已生成: _u_page3.sql")
