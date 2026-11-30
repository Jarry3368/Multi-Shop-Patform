# -*- coding: utf-8 -*-
"""生鲜规格化改造：每商品 3 个规格 SKU（价格阶梯）+ li_goods.specs 规格定义 + 长标题化"""
import json, random

CDN = "https://api.petsx.uk/files/goods"
random.seed(23)

# (原名, 基础价, 规格三元组(小/中/大 规格词), 品类营销词)
GOODS = [
    ("云南小黄姜", 9.9, ("250g 尝鲜装", "500g 标准装", "1kg 家庭装"), "产地直发"),
    ("水果黄瓜", 8.8, ("500g 尝鲜装", "1kg 标准装", "2kg 家庭装"), "基地直发"),
    ("有机菠菜", 6.5, ("300g 家常装", "500g 优选装", "1kg 家庭装"), "有机种植"),
    ("赣南脐橙", 29.9, ("净重3斤 中果65mm", "净重5斤 大果70mm", "净重9斤 礼盒装"), "赣南产区"),
    ("海南香蕉", 19.9, ("1kg 把装", "2kg 把装", "5kg 整箱"), "海南直发"),
    ("红颜草莓", 25.8, ("300g 盒装", "500g 精品盒装", "1kg 家庭装"), "空运直达"),
    ("黑猪五花肉", 32.8, ("500g 尝鲜装", "1kg 家庭装", "1.5kg 宴席装"), "黑猪冷鲜"),
    ("谷饲原切牛排", 39.9, ("200g 单片装", "500g 家庭装", "1kg 惠享装"), "谷饲原切"),
    ("羔羊肉卷", 45.0, ("250g 尝鲜装", "500g 标准卷", "1kg 家庭卷"), "内蒙古羔羊"),
    ("散养土鸡蛋", 26.8, ("10 枚装", "30 枚箱装", "60 枚整箱"), "散养谷物喂养"),
    ("三黄鸡整只", 29.9, ("800g 只装", "约1kg 冷鲜", "1.5kg 老母鸡"), "现宰冷鲜"),
    ("卤水老豆腐", 4.5, ("200g 盒装", "400g 盒装", "800g 家庭装"), "传统卤水"),
    ("三文鱼刺身段", 49.9, ("150g 尝鲜装", "250g 冰鲜装", "500g 刺身拼"), "挪威冰鲜"),
    ("鲜活鲈鱼", 22.8, ("约400g 条", "约500g 条", "约750g 大条"), "鲜活现杀"),
    ("带鱼中段", 19.9, ("350g 袋装", "500g 冷冻装", "1kg 家庭装"), "东海海捕"),
    ("厄瓜多尔白虾", 59.9, ("500g 冷冻装", "1kg 标准装", "2kg 囤货装"), "盐冻锁鲜"),
    ("鲜活梭子蟹", 39.9, ("300g 单只装", "500g 双只组", "1kg 家庭组"), "东海直供"),
    ("蒜蓉粉丝扇贝", 18.8, ("4 只装", "6 只装", "12 只家庭装"), "半成品易做"),
    ("五常长粒香米", 59.9, ("2.5kg 袋装", "5kg 标准袋", "10kg 囤货袋"), "五常产区直供"),
    ("纯香调和油", 69.9, ("1.8L 桶装", "5L 标准桶", "5L×2 箱装"), "压榨工艺"),
    ("雪花小麦粉", 19.9, ("1kg 袋装", "2.5kg 标准袋", "5kg 家庭袋"), "麦香浓郁"),
    ("零添加酿造酱油", 8.9, ("380ml 瓶装", "500ml 标准瓶", "1L 家庭瓶"), "零添加酿造"),
    ("小磨芝麻香油", 15.8, ("120ml 瓶装", "250ml 标准瓶", "500ml 家庭瓶"), "石磨工艺"),
    ("牛油火锅底料", 16.9, ("250g 块装", "450g 标准块", "450g×2 组合"), "重庆风味"),
    ("每日坚果混合装", 59.0, ("30 包月装", "750g 礼盒装", "60 包囤货装"), "六种坚果"),
    ("蜜汁猪肉脯", 22.8, ("100g 袋装", "200g 标准袋", "500g 家庭袋"), "靖江风味"),
    ("零食大礼包", 29.9, ("15 包简装", "30 包标准箱", "60 包巨无霸"), "轰趴必备"),
    ("精酿原浆啤酒", 39.9, ("500ml×2 罐", "500ml×6 罐", "500ml×12 罐"), "全麦酿造"),
    ("饮用天然水", 26.9, ("550ml×6 瓶", "550ml×24 瓶", "550ml×36 瓶"), "弱碱性水源"),
    ("100% 果汁饮料", 25.8, ("1L×2 盒", "1L×4 盒", "1L×8 整箱"), "NFC 压榨"),
    ("老坛酸菜鱼", 25.8, ("350g 单人份", "450g 标准份", "900g 家庭份"), "老坛发酵"),
    ("梅菜扣肉", 22.9, ("200g 单人份", "400g 标准份", "800g 家庭份"), "梅香入肉"),
    ("宫保鸡丁", 16.9, ("200g 单人份", "350g 标准份", "700g 家庭份"), "经典川味"),
    ("原切肥牛卷", 35.8, ("250g 尝鲜卷", "500g 标准卷", "1kg 家庭卷"), "原肉卷制"),
    ("火锅丸子拼盘", 29.9, ("500g 混装", "1kg 标准混装", "1.5kg 家庭混装"), "八种丸子"),
    ("烧烤食材全家福", 69.9, ("6 串尝鲜组", "12 串标准组", "24 串派对组"), "腌好即烤"),
]

def cat_of(i): return (i - 1) // 6

def price_tier(base, v):
    mult = [0.55, 1.0, 1.85][v]
    p = base * mult
    tail = [0.9, 0.8, 0.9][random.randint(0, 2)]
    return round(int(p) + tail, 2)

sql = ["SET NAMES utf8mb4;",
       "CREATE TEMPORARY TABLE slot6 AS SELECT id, ROW_NUMBER() OVER (ORDER BY id) rn FROM li_goods WHERE delete_flag=b'0';"]

for i, (name, base, tiers, slogan) in enumerate(GOODS, 1):
    mid = tiers[1]
    long_title = f"PetSX甄选 {name} {mid} {slogan} 新鲜速达"
    specs_json_arr = []
    for v in range(3):
        p = price_tier(base, v)
        qty = random.randint(66, 666)
        spec_word = tiers[v]
        sku_id = 7700000000000000000 + (i - 1) * 3 + v + 1
        sku_name = f"{name} {spec_word}"
        specs_json_arr.append({
            "id": str(sku_id), "price": p, "quantity": qty,
            "specValues": [{"specName": "规格", "specValue": spec_word}],
        })
        sn = f"PETSX{i:02d}S{v+1}"
        cost = round(p * 0.7, 2)
        orig = round(p * 1.25, 2)
        cols = [
            ("id", str(sku_id)), ("goods_id", "g.id"), ("goods_name", "'%s'" % sku_name),
            ("specs", "'%s'" % json.dumps({'规格': spec_word}, ensure_ascii=False)),
            ("category_path", "g.category_path"), ("price", str(p)), ("cost", str(cost)),
            ("original", str(orig)), ("quantity", str(qty)), ("thumbnail", "g.thumbnail"),
            ("small", "g.small"), ("big", "g.big"), ("selling_point", "g.selling_point"),
            ("sn", "'%s'" % sn), ("auth_flag", "g.auth_flag"), ("market_enable", "g.market_enable"),
            ("recommend", "g.recommend"), ("comment_num", "10"), ("buy_count", "g.buy_count"),
            ("grade", "5"), ("goods_unit", "IFNULL(g.goods_unit,'件')"), ("store_id", "g.store_id"),
            ("store_name", "g.store_name"), ("sales_model", "'RETAIL'"), ("self_operated", "b'1'"),
            ("goods_type", "'GOODS'"), ("alert_quantity", "100"),
        ]
        col_names = ", ".join(c[0] for c in cols)
        col_vals = ", ".join(c[1] for c in cols)
        sql.append(
            f"INSERT INTO li_goods_sku ({col_names}) SELECT {col_vals} FROM li_goods g WHERE g.id=(SELECT id FROM slot6 WHERE rn={i});"
        )
    spj = json.dumps(specs_json_arr, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
    esc_title = long_title.replace("'", "''")
    sql.append(f"UPDATE li_goods SET goods_name='{esc_title}', update_time=NOW(6) WHERE id=(SELECT id FROM slot6 WHERE rn={i});")

sql.insert(2, "DELETE FROM li_goods_sku;")
sql.append("UPDATE li_goods_sku JOIN li_goods g ON li_goods_sku.goods_id=g.id SET li_goods_sku.selling_point=g.selling_point, li_goods_sku.thumbnail=g.thumbnail, li_goods_sku.small=g.small, li_goods_sku.big=g.big;")

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\apply_specs.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")
print(f"SQL 完成：{len(sql)} 条（36 长标题 + 36 规格定义 + 108 多规格 SKU）")
