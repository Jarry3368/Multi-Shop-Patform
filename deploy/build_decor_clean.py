# -*- coding: utf-8 -*-
"""首页装修清洗 v3：热词餐饮化 + 所有楼层演示商品(电子/日百)替换为在售真实餐饮商品"""
import json, subprocess, random

random.seed(31)
CDN = "https://api.petsx.uk/files/goods"

# ---------- 热词（餐饮） ----------
HOTWORDS = ["赣南脐橙", "三文鱼", "谷饲牛排", "火锅底料", "五常大米", "肥牛卷"]

# ---------- 演示商品特征词（命中即替换） ----------
DEMO_HINTS = ["旗舰 5G", "蓝牙耳机", "笔记本", "智能手表", "精华露", "咖啡机", "跑步鞋", "加湿器", "太阳镜", "手机"]

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

# ---------- 拉装修 JSON + 在售商品池 ----------
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_pool.sql", "w", encoding="utf-8").write(
    "SELECT g.id, g.goods_name, g.price, g.thumbnail, MIN(s.id) FROM li_goods g "
    "JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 "
    "WHERE g.delete_flag=b'0' AND g.market_enable='UPPER' AND g.auth_flag='PASS' AND g.quantity>0 AND g.thumbnail LIKE '%r%_%' "
    "GROUP BY g.id, g.goods_name, g.price, g.thumbnail ORDER BY RAND() LIMIT 40;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page.sql', 'ubuntu@43.129.229.166:/tmp/q_page.sql'])
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_pool.sql', 'ubuntu@43.129.229.166:/tmp/q_pool.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_page.sql"]).strip()
raw_pool = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_pool.sql"]).strip()

pool = []
for line in raw_pool.split("\n"):
    p = line.split("\t")
    if len(p) >= 5 and p[3] and "NULL" not in p[3]:
        pool.append({"goodsId": p[0], "skuId": p[4], "goodsName": p[1], "price": float(p[2]), "thumbnail": p[3]})
print(f"在售商品池: {len(pool)}")

page = json.loads(raw_page)

# ---------- 遍历替换 ----------
stats = {"hotwords": 0, "goods_arrays": 0, "items": 0}

def is_demo_item(item):
    if not isinstance(item, dict):
        return False
    gn = str(item.get("goodsName") or "")
    return any(h in gn for h in DEMO_HINTS)

pool_idx = [0]
def next_pool():
    p = pool[pool_idx[0] % len(pool)]
    pool_idx[0] += 1
    return p

def walk(node):
    if isinstance(node, dict):
        opts = node.get("options") or {}
        # 热词
        hw = opts.get("hotWords")
        if isinstance(hw, list) and hw and any(("iPhone" in str(x)) or ("戴森" in str(x)) or ("跑鞋" in str(x)) for x in hw):
            opts["hotWords"] = HOTWORDS
            stats["hotwords"] += 1
        # 楼层商品数组（任何组件的 options.goods，含演示特征的条目整组替换）
        goods = opts.get("goods")
        if isinstance(goods, list) and len(goods) > 0 and any(is_demo_item(g) for g in goods):
            new_arr = []
            for gi, item in enumerate(goods):
                src = pool[pool_idx[0] % len(pool)]
                pool_idx[0] += 1
                new_arr.append({
                    "id": src["skuId"], "goodsId": src["goodsId"],
                    "goodsName": src["goodsName"],
                    "price": src["price"], "originalPrice": round(src["price"] * 1.25, 2),
                    "thumbnail": src["thumbnail"],
                })
            opts["goods"] = new_arr
            stats["goods_arrays"] += 1
            stats["items"] += len(new_arr)
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)

walk(page)
print(f"替换统计: 热词组 {stats['hotwords']} | 商品楼层 {stats['goods_arrays']} 组 / {stats['items']} 条")

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_page2.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
print("UPDATE 已生成: _u_page2.sql")
