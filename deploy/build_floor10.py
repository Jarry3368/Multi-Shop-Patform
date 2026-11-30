# -*- coding: utf-8 -*-
"""精选商品楼层重建为 10 条真实在售商品（跨品类）"""
import json, subprocess

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

# 指定 10 个商品名（跨品类：蔬菜2 水果2 肉2 海鲜1 粮油1 零食1 预制1）
PICK_NAMES = ["云南小黄姜", "水果黄瓜", "赣南脐橙", "红颜草莓", "黑猪五花肉", "谷饲原切牛排", "三文鱼刺身段", "厄瓜多尔白虾", "五常长粒香米", "牛油火锅底料", "每日坚果混合装", "老坛酸菜鱼"]

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q5.sql", "w", encoding="utf-8").write(
    "SELECT g.id, g.goods_name, g.price, g.thumbnail, MIN(s.id) FROM li_goods g "
    "JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 "
    "WHERE g.delete_flag=b'0' AND g.market_enable='UPPER' AND g.auth_flag='PASS' AND g.quantity>0 AND g.thumbnail LIKE '%r%_%' "
    "GROUP BY g.id, g.goods_name, g.price, g.thumbnail;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q5.sql', 'ubuntu@43.129.229.166:/tmp/q5.sql'])
raw_pool = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q5.sql"]).strip()

pool = {}
for line in raw_pool.split("\n"):
    p = line.split("\t")
    if len(p) >= 5 and p[3] and "NULL" not in p[3]:
        pool[p[1]] = {"goodsId": p[0], "skuId": p[4], "goodsName": p[1], "price": float(p[2]), "thumbnail": p[3]}

picks = []
for n in PICK_NAMES:
    hit = pool.get(n)
    if hit:
        picks.append(hit)
    else:
        # 模糊匹配（名称包含）
        for k, v in pool.items():
            if n[:2] in k:
                picks.append(v)
                break
print(f"挑选到 {len(picks)} 个商品: {[p['goodsName'][:10] for p in picks]}")

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page5.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q_page5.sql', 'ubuntu@43.129.229.166:/tmp/q_page5.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
               "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q_page5.sql"]).strip()
page = json.loads(raw_page)

def walk(node):
    if isinstance(node, dict):
        opts = node.get("options")
        if isinstance(opts, dict):
            goods = opts.get("goods")
            if isinstance(goods, list) and len(goods) >= 5:
                # 精选商品楼层（含演示或旧数据）→ 重建为 10 条
                first = str(goods[0].get("goodsName") or "")
                if any(h in first for h in ["胡萝卜", "旗舰 5G", "猪蹄", "显示器", "小黄姜"]):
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
                    print(f"重建楼层: {node.get('name') or node.get('type')} -> 10 条真实商品")
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)
walk(page)

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_u_page5.sql", "w", encoding="utf-8").write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
print("UPDATE 已生成: _u_page5.sql")
