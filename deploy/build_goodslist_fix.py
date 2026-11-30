# -*- coding: utf-8 -*-
"""goodsList 楼层整组重建：12 条真实在售商品（真实 goodsId/skuId，修复下架与演示残留）"""
import json, subprocess

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

# ---------- 拉装修 JSON + 在售商品池（12 个不同商品） ----------
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page4.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_pool4.sql", "w", encoding="utf-8").write(
    "SELECT g.id, g.goods_name, g.price, g.thumbnail, MIN(s.id) FROM li_goods g "
    "JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 "
    "WHERE g.delete_flag=b'0' AND g.market_enable='UPPER' AND g.auth_flag='PASS' AND g.quantity>0 AND g.thumbnail LIKE '%r%_%' "
    "GROUP BY g.id, g.goods_name, g.price, g.thumbnail LIMIT 12;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page4.sql', 'ubuntu@43.129.229.166:/tmp/q_page4.sql'])
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_pool4.sql', 'ubuntu@43.129.229.166:/tmp/q_pool4.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_page4.sql"]).strip()
raw_pool = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_pool4.sql"]).strip()

page = json.loads(raw_page)
pool = []
for line in raw_pool.split("\n"):
    p = line.split("\t")
    if len(p) >= 5 and p[3] and "NULL" not in p[3]:
        pool.append({"skuId": p[4], "goodsId": p[0], "goodsName": p[1], "price": float(p[2]), "thumbnail": p[3]})
print(f"在售商品池: {len(pool)}")

# ---------- 定位 goodsList 楼层并整组重建 ----------
stats = {"n": 0}
def walk(node):
    if isinstance(node, dict):
        opts = node.get("options")
        if isinstance(opts, dict):
            goods = opts.get("goods")
            if isinstance(goods, list) and len(goods) > 0:
                new_arr = []
                for gi, _ in enumerate(goods):
                    src = pool[gi % len(pool)]
                    new_arr.append({
                        "id": src["skuId"], "goodsId": src["goodsId"],
                        "goodsName": src["goodsName"],
                        "price": str(src["price"]), "originalPrice": str(round(src["price"] * 1.25, 2)),
                        "thumbnail": src["thumbnail"],
                    })
                opts["goods"] = new_arr
                stats["n"] += len(new_arr)
                print(f"  重建楼层: {node.get('name') or node.get('type')} ({len(new_arr)} 条)")
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)
walk(page)
print(f"重建统计: {stats['n']} 条")

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_page4.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
print("UPDATE 已生成: _u_page4.sql")
