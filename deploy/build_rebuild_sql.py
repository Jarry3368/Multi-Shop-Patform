# -*- coding: utf-8 -*-
"""生成餐饮化改造 SQL：重建分类树 + 改造 36 商品 + 软删旧数据 + 重写首页装修 JSON"""
import json, random

BASE = r"E:\BUILD_SOFT_PROJECT\plilishop\deploy"
CDN = "https://api.petsx.uk/files/goods"

# ---------- 新分类树 ----------
# 一级
L1 = [
    ("9100000000000000001", "生鲜果蔬", 1),
    ("9100000000000000002", "肉禽蛋品", 2),
    ("9100000000000000003", "水产海鲜", 3),
    ("9100000000000000004", "粮油调味", 4),
    ("9100000000000000005", "零食酒饮", 5),
    ("9100000000000000006", "预制食材", 6),
]
# 二级 (id, name, parent, sort)
L2 = [
    ("9100000000000000101", "时令蔬菜", "9100000000000000001", 1),
    ("9100000000000000102", "新鲜水果", "9100000000000000001", 2),
    ("9100000000000000103", "猪牛羊肉", "9100000000000000002", 1),
    ("9100000000000000104", "禽蛋豆制", "9100000000000000002", 2),
    ("9100000000000000105", "鱼类",     "9100000000000000003", 1),
    ("9100000000000000106", "虾蟹贝类", "9100000000000000003", 2),
    ("9100000000000000107", "米面粮油", "9100000000000000004", 1),
    ("9100000000000000108", "调味酱料", "9100000000000000004", 2),
    ("9100000000000000109", "休闲零食", "9100000000000000005", 1),
    ("9100000000000000110", "酒水饮料", "9100000000000000005", 2),
    ("9100000000000000111", "预制菜肴", "9100000000000000006", 1),
    ("9100000000000000112", "火锅烧烤", "9100000000000000006", 2),
]
L1_KEYS = ["sxsg", "rqdp", "schx", "lytw", "lsjy", "yzsc"]
L2_BY_GOOD = {  # 按商品序号(1-36) -> 二级id
}
# ---------- 36 商品 ----------
GOODS = [
    ("云南小黄姜", "500g 装", 0, 9.9, "鲜辣多汁 炒菜去腥必备"),
    ("水果黄瓜", "1kg 装", 0, 8.8, "清脆爽口 即食凉拌皆宜"),
    ("有机菠菜", "300g 盒装", 0, 6.5, "基地直供 叶嫩无农残"),
    ("赣南脐橙", "5 斤装", 1, 29.9, "皮薄多汁 酸甜爆汁"),
    ("海南香蕉", "2kg 把装", 1, 19.9, "自然熟 软糯香甜"),
    ("红颜草莓", "300g 盒装", 1, 25.8, "空运直达 颗颗饱满"),
    ("黑猪五花肉", "500g 冷鲜", 2, 32.8, "肥瘦相间 红烧首选"),
    ("谷饲原切牛排", "200g 片装", 2, 39.9, "原肉整切 煎烤嫩滑"),
    ("羔羊肉卷", "500g 卷装", 2, 45.0, "内蒙古羔羊 涮煮不膻"),
    ("散养土鸡蛋", "30 枚箱装", 3, 26.8, "谷物喂养 蛋黄金黄"),
    ("三黄鸡整只", "约1kg 冷鲜", 3, 29.9, "现宰冷鲜 皮薄肉嫩"),
    ("卤水老豆腐", "400g 盒装", 3, 4.5, "传统卤水 豆香浓郁"),
    ("三文鱼刺身段", "250g 冰鲜", 4, 49.9, "冰鲜直达 刺身级"),
    ("鲜活鲈鱼", "约500g 条", 4, 22.8, "鲜活现杀 清蒸鲜美"),
    ("带鱼中段", "500g 冷冻", 4, 19.9, "海捕带鱼 段段厚实"),
    ("厄瓜多尔白虾", "1kg 冷冻", 5, 59.9, "盐冻锁鲜 Q弹饱满"),
    ("鲜活梭子蟹", "500g 组", 5, 39.9, "东海直供 膏肥肉满"),
    ("蒜蓉粉丝扇贝", "6 只装", 5, 18.8, "半成品 加热即食"),
    ("五常长粒香米", "5kg 袋装", 6, 59.9, "五常产区 米香绵长"),
    ("纯香调和油", "5L 桶装", 6, 69.9, "压榨工艺 烟点高"),
    ("雪花小麦粉", "2.5kg 袋装", 6, 19.9, "麦香浓郁 筋道适中"),
    ("零添加酿造酱油", "500ml 瓶装", 7, 8.9, "纯粮酿造 鲜咸回甘"),
    ("小磨芝麻香油", "250ml 瓶装", 7, 15.8, "石磨工艺 滴滴香浓"),
    ("牛油火锅底料", "450g 块装", 7, 16.9, "重庆风味 麻辣醇厚"),
    ("每日坚果混合装", "750g 礼盒", 8, 59.0, "六种坚果 科学配比"),
    ("蜜汁猪肉脯", "200g 袋装", 8, 22.8, "靖江风味 甜香耐嚼"),
    ("零食大礼包", "整箱 30 包", 8, 29.9, "膨化糖果 轰趴必备"),
    ("精酿原浆啤酒", "500ml×6 罐", 9, 39.9, "全麦酿造 口感醇厚"),
    ("饮用天然水", "550ml×24 瓶", 9, 26.9, "弱碱性水源 清爽甘洌"),
    ("100% 果汁饮料", "1L×4 盒", 9, 25.8, " NFC 压榨 无添加糖"),
    ("老坛酸菜鱼", "450g 加热即食", 10, 25.8, "老坛发酵 酸辣开胃"),
    ("梅菜扣肉", "400g 加热即食", 10, 22.9, "梅香入肉 肥而不腻"),
    ("宫保鸡丁", "350g 加热即食", 10, 16.9, "经典川味 荔枝口"),
    ("原切肥牛卷", "500g 涮煮", 11, 35.8, "原肉卷制 涮煮不散"),
    ("火锅丸子拼盘", "1kg 混装", 11, 29.9, "八种丸子 一盘满足"),
    ("烧烤食材全家福", "12 串组", 11, 69.9, "腌好即烤 荤素搭配"),
]
# 商品序号 -> 二级分类索引（12 组，每组 3 个）
CAT_OF = {}
for i in range(36):
    CAT_OF[i + 1] = L2[(i - 1) // 3]  # (i-1)//3 = 0..11 对应 L2 顺序

STORE_ID = "1376369067769724928"  # 自营店
STORE_NAME = "PetSX 甄选"

sql = []
sql.append("SET NAMES utf8mb4;")
# ---------- 1. 软删全部旧分类，插入新分类 ----------
sql.append("UPDATE li_category SET delete_flag=b'1' WHERE delete_flag=b'0';")
for idx, (cid, name, sort) in enumerate(L1, 1):
    sql.append(
        f"INSERT INTO li_category (id, create_by, create_time, delete_flag, update_by, update_time, commission_rate, image, level, name, parent_id, sort_order, support_channel) "
        f"VALUES ({cid}, 'admin', NOW(6), b'0', 'admin', NOW(6), 5.00, '{CDN}/c{idx:02d}.png', 0, '{name}', 0, {sort}, b'1');"
    )
for cid, name, parent, sort in L2:
    sql.append(
        f"INSERT INTO li_category (id, create_by, create_time, delete_flag, update_by, update_time, commission_rate, image, level, name, parent_id, sort_order, support_channel) "
        f"VALUES ({cid}, 'admin', NOW(6), b'0', 'admin', NOW(6), 5.00, NULL, 1, '{name}', {parent}, {sort}, b'1');"
    )
sql.append("-- 店铺改名")
sql.append(f"UPDATE li_store SET store_name='{STORE_NAME}' WHERE id={STORE_ID};")

# ---------- 2. 选取 36 个结构完好的商品作为改造载体，其余软删 ----------
sql.append("CREATE TEMPORARY TABLE keep_ids AS SELECT id FROM li_goods WHERE delete_flag=b'0' AND market_enable='UPPER' AND auth_flag='PASS' ORDER BY id LIMIT 36;")
sql.append("UPDATE li_goods SET delete_flag=b'1' WHERE delete_flag=b'0' AND id NOT IN (SELECT id FROM keep_ids);")
sql.append("UPDATE li_goods_sku SET delete_flag=b'1' WHERE delete_flag=b'0' AND goods_id NOT IN (SELECT id FROM keep_ids);")
sql.append("UPDATE li_goods SET store_id={s}, store_name='{n}' WHERE id IN (SELECT id FROM keep_ids);".format(s=STORE_ID, n=STORE_NAME))
sql.append("UPDATE li_goods_sku gs JOIN li_goods g ON gs.goods_id=g.id SET gs.store_id={s} WHERE g.id IN (SELECT id FROM keep_ids);".format(s=STORE_ID))

# ---------- 3. 改造 36 商品（goods + sku） ----------
sql.append("CREATE TEMPORARY TABLE slot AS SELECT id, ROW_NUMBER() OVER (ORDER BY id) rn FROM keep_ids;")
random.seed(42)
for i, (name, spec, cat_idx, price, point) in enumerate(GOODS, 1):
    l2id = L2[(i - 1) // 3][0]
    l1id = L1[(i - 1) // 6][0]
    path = f"{l1id},{l2id}"
    img = f"{CDN}/g{i:02d}.png"
    qty = random.randint(88, 999)
    cost = round(price * 0.7, 2)
    orig = round(price * 1.25, 2)
    sn = f"PETSX{i:04d}"
    rec = 1 if i % 5 == 0 else 0
    sql.append(
        f"UPDATE li_goods SET goods_name='{name}', selling_point='{point}', intro='<p>{name} {spec} —— {point}</p>', "
        f"price={price}, cost={cost}, original={orig}, quantity={qty}, thumbnail='{img}', small='{img}', big='{img}', "
        f"category_path='{path}', store_category_path=NULL, sn='{sn}', "
        f"goods_unit='件', recommend={rec}, buy_count=FLOOR(RAND()*200), update_time=NOW(6) "
        f"WHERE id=(SELECT id FROM slot WHERE rn={i});"
    )
    # 相册表：为每个商品插入一条（goods_gallery 无 delete_flag，用先删后插）
    sql.append(
        f"DELETE FROM li_goods_gallery WHERE goods_id=(SELECT id FROM slot WHERE rn={i});"
    )
    sql.append(
        f"INSERT INTO li_goods_gallery (id, create_by, goods_id, is_default, original, small, sort, thumbnail) "
        f"VALUES ({9200000000000000000 + i}, 'admin', (SELECT id FROM slot WHERE rn={i}), b'1', '{img}', '{img}', 1, '{img}');"
    )
    sql.append(
        f"UPDATE li_goods_sku SET goods_name='{name}', price={price}, cost={cost}, quantity={qty}, "
        f"thumbnail='{img}', sn='{sn}{i}', update_time=NOW(6) "
        f"WHERE goods_id=(SELECT id FROM slot WHERE rn={i});"
    )

# ---------- 4. 装修 JSON 重写 ----------
page = json.load(open(f"{BASE}/analysis_tmp_page.json", encoding="utf-8"))
def walk(node, fn):
    if isinstance(node, dict):
        fn(node)
        for v in node.values():
            walk(v, fn)
    elif isinstance(node, list):
        for v in node:
            walk(v, fn)

# 4a. 楼层 tab 分类 ID -> 新一级分类（按出现顺序轮换）
tab_seq = iter([x[0] for x in L1])
def fix_tab(node):
    if isinstance(node, dict) and node.get("dataType") == "category":
        try:
            node["value"] = next(tab_seq)
        except StopIteration:
            node["value"] = L1[0][0]
walk(page, fix_tab)

# 4b. categoryMegaMenu 静态文案 -> 餐饮文案
mega = {
    "生鲜果蔬": {"时令蔬菜": ["叶菜根茎", "菌菇笋类", "有机专区", "当日达"], "新鲜水果": ["国产水果", "进口水果", "瓜果梨桃", "莓果礼盒"]},
    "肉禽蛋品": {"猪牛羊肉": ["冷鲜猪肉", "原切牛排", "羔羊肉", "冷冻肉类"], "禽蛋豆制": ["整鸡鸭鹅", "蛋品", "豆制品", "熟食卤味"]},
    "水产海鲜": {"鱼类": ["冰鲜海鱼", "淡水活鱼", "三文鱼", "带鱼黄鱼"], "虾蟹贝类": ["白虾基围虾", "梭子蟹大闸蟹", "扇贝生蚝", "鱿鱼八爪"]},
    "粮油调味": {"米面粮油": ["五常大米", "面粉面条", "食用油", "杂粮谷物"], "调味酱料": ["酱油醋", "火锅底料", "香辛料", "复合调味"]},
    "零食酒饮": {"休闲零食": ["坚果炒货", "肉干肉脯", "膨化糕点", "糖果巧克力"], "酒水饮料": ["精酿啤酒", "白酒红酒", "果汁饮用水", "茶饮咖啡"]},
    "预制食材": {"预制菜肴": ["加热即食", "酸菜鱼", "经典菜系", "招牌硬菜"], "火锅烧烤": ["肥牛羊肉卷", "丸子滑类", "烧烤串类", "锅具蘸料"]},
}
mega_list = [{"name": k, "subCategories": [{"name": sk, "items": sv} for sk, sv in v.items()]} for k, v in mega.items()]
def fix_mega(node):
    if isinstance(node, dict) and node.get("type") == "categoryMegaMenu":
        node.setdefault("options", {})["categories"] = mega_list
walk(page, fix_mega)

# 4c. 猜你喜欢 goods 数组 -> 前 15 个新商品
pick = []
for i in range(1, 16):
    name, spec, _, price, _ = GOODS[i * 2 % 36]  # 间隔取样
    gi = (i * 2 % 36) if (i * 2 % 36) != 0 else 36
    pick.append({
        "id": str(10000 + i), "goodsId": "", "goodsName": name,
        "price": price, "originalPrice": round(price * 1.2, 2),
        "thumbnail": f"{CDN}/g{gi:02d}.png",
    })
def fix_feed(node):
    if isinstance(node, dict) and node.get("type") == "recommendFeed":
        node.setdefault("options", {})["goods"] = pick
walk(page, fix_feed)

new_json = json.dumps(page, ensure_ascii=False)
new_json_esc = new_json.replace("\\", "\\\\").replace("'", "''")
sql.append(f"UPDATE li_page_data SET page_data='{new_json_esc}' WHERE id=2115743299818201089;")

open(f"{BASE}/rebuild_food.sql", "w", encoding="utf-8").write("\n".join(s.rstrip(";") + ";" for s in sql) + "\n")
print(f"SQL 生成完成：{len(sql)} 条语句 -> rebuild_food.sql")
print(f"分类：软删旧 + 新增 {len(L1)} 一级 + {len(L2)} 二级；商品：改造 36 / 软删其余；装修 JSON 已重写（{len(new_json)} 字符）")
