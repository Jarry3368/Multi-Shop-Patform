# -*- coding: utf-8 -*-
"""详情完善 SQL：SKU 真实主图 + 商品参数(params JSON) + 商品评价(每品 3 条) + 评价数回填"""
import json, random

CDN = "https://api.petsx.uk/files/goods"
random.seed(7)

GOODS = [
    ("云南小黄姜", "500g 装", "云南"), ("水果黄瓜", "1kg 装", "山东"), ("有机菠菜", "300g 盒装", "江苏"),
    ("赣南脐橙", "5 斤装", "江西赣州"), ("海南香蕉", "2kg 把装", "海南"), ("红颜草莓", "300g 盒装", "辽宁丹东"),
    ("黑猪五花肉", "500g 冷鲜", "四川"), ("谷饲原切牛排", "200g 片装", "内蒙古"), ("羔羊肉卷", "500g 卷装", "内蒙古"),
    ("散养土鸡蛋", "30 枚箱装", "湖北"), ("三黄鸡整只", "约1kg 冷鲜", "广东"), ("卤水老豆腐", "400g 盒装", "本地"),
    ("三文鱼刺身段", "250g 冰鲜", "挪威"), ("鲜活鲈鱼", "约500g 条", "广东"), ("带鱼中段", "500g 冷冻", "东海"),
    ("厄瓜多尔白虾", "1kg 冷冻", "厄瓜多尔"), ("鲜活梭子蟹", "500g 组", "浙江"), ("蒜蓉粉丝扇贝", "6 只装", "山东"),
    ("五常长粒香米", "5kg 袋装", "黑龙江五常"), ("纯香调和油", "5L 桶装", "山东"), ("雪花小麦粉", "2.5kg 袋装", "河南"),
    ("零添加酿造酱油", "500ml 瓶装", "广东"), ("小磨芝麻香油", "250ml 瓶装", "河南"), ("牛油火锅底料", "450g 块装", "重庆"),
    ("每日坚果混合装", "750g 礼盒", "混合产地"), ("蜜汁猪肉脯", "200g 袋装", "江苏靖江"), ("零食大礼包", "整箱 30 包", "混合产地"),
    ("精酿原浆啤酒", "500ml×6 罐", "山东"), ("饮用天然水", "550ml×24 瓶", "长白山"), ("100% 果汁饮料", "1L×4 盒", "混合产地"),
    ("老坛酸菜鱼", "450g 加热即食", "四川"), ("梅菜扣肉", "400g 加热即食", "广东"), ("宫保鸡丁", "350g 加热即食", "四川"),
    ("原切肥牛卷", "500g 涮煮", "内蒙古"), ("火锅丸子拼盘", "1kg 混装", "福建"), ("烧烤食材全家福", "12 串组", "混合产地"),
]

# 品类 -> 参数模板（保质期/储存/配送）
CAT_CFG = {
    0: ("3 天（冷藏）", "0-4℃ 冷藏保存", "冷链配送"), 1: ("7 天（冷藏）", "0-4℃ 冷藏保存", "冷链配送"),
    2: ("18 个月（冷冻）", "-18℃ 冷冻保存", "冷链配送"), 3: ("常温 12 个月", "阴凉干燥避光保存", "普通快递"),
    4: ("常温 12 个月", "阴凉避光保存", "普通快递"), 5: ("12 个月（冷冻）", "-18℃ 冷冻保存", "冷链配送"),
}
# 每商品序号 -> 品类 idx（与 build_rebuild_sql 同规则：每 6 个一类）
def cat_of(i): return (i - 1) // 6

COMMENTS = [
    "食材很新鲜，包装也很严实，冰袋都没化，好评！",
    "第二次回购了，家人都说好，做法简单味道正。",
    "物流速度很快，早上下单晚上就到，新鲜度满分。",
    "分量足，性价比高，比超市划算太多了。",
    "包装干净整洁，日期新鲜，吃着放心。",
    "味道很正，做出来全家都爱吃，会一直回购。",
    "客服态度好，有问题秒回，购物体验很棒。",
    "冷链配送很给力，收到时还是冰的，品质有保障。",
    "个头均匀，品相好，朋友看了也来下单了。",
    "老客户了，品质一直很稳定，值得信赖。",
    "做火锅/家宴都合适，一次买了好几份。",
    "口感很棒，孩子特别爱吃，推荐给同事了。",
]
NAMES = ["食客老张", "爱吃的小鹿", "元气满满", "深夜食堂长", " Sunny日常", "橘子汽水", "干饭第一名", "柠檬不酸", "大厨小白", "辣不加钱", "小确幸", "糖醋排骨侠"]

sql = ["SET NAMES utf8mb4;",
       "CREATE TEMPORARY TABLE slot3 AS SELECT id, ROW_NUMBER() OVER (ORDER BY id) rn FROM li_goods WHERE delete_flag=b'0';"]

eval_rows = []
for i, (name, spec, origin) in enumerate(GOODS, 1):
    cfg = CAT_CFG[cat_of(i)]
    shelf_life, storage, shipping = cfg
    params = [
        {"paramId": f"p{i}1", "paramName": "商品产地", "paramValue": origin, "isIndex": 1},
        {"paramId": f"p{i}2", "paramName": "净含量规格", "paramValue": spec, "isIndex": 1},
        {"paramId": f"p{i}3", "paramName": "保质期", "paramValue": shelf_life, "isIndex": 0},
        {"paramId": f"p{i}4", "paramName": "储存方式", "paramValue": storage, "isIndex": 0},
        {"paramId": f"p{i}5", "paramName": "配送方式", "paramValue": shipping, "isIndex": 0},
        {"paramId": f"p{i}6", "paramName": "品牌", "paramValue": "PetSX 甄选", "isIndex": 1},
    ]
    pj = json.dumps(params, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
    main = f"{CDN}/r{i:02d}_1.jpg"
    sql.append(f"UPDATE li_goods SET params='{pj}', comment_num=3, update_time=NOW(6) WHERE id=(SELECT id FROM slot3 WHERE rn={i});")
    sql.append(f"UPDATE li_goods_sku SET thumbnail='{main}', small='{main}' WHERE goods_id=(SELECT id FROM slot3 WHERE rn={i});")
    # 每商品 3 条评价
    picks = random.sample(range(len(COMMENTS)), 3)
    for n in range(3):
        cn = NAMES[(i * 3 + n) % len(NAMES)]
        content = COMMENTS[picks[n]]
        g = 5 if n != 2 else 4
        eval_rows.append(
            f"INSERT INTO li_member_evaluation (id, create_by, create_time, delete_flag, content, goods_id, goods_image, goods_name, grade, have_image, member_name, order_no, reply, status, top, delivery_score, description_score, service_score, store_id, store_name) "
            f"SELECT {7500000000000000000 + i * 10 + n}, 'admin', NOW(6) - INTERVAL {n + 1} DAY, b'0', '{content}', g.id, g.thumbnail, g.goods_name, {g}, 0, '{cn}', CONCAT('DEMO', {i}{n:02d}), '感谢您的认可，欢迎再次光临！', 'PASS', 0, {g}, {g}, {g}, g.store_id, g.store_name FROM li_goods g JOIN slot3 ON g.id=slot3.id WHERE slot3.rn={i};"
        )
sql.extend(eval_rows)

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\apply_detail.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")
print(f"SQL 生成完成：{len(sql)} 条（36 SKU 主图 + 36 params + 108 评价）")
