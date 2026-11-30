# -*- coding: utf-8 -*-
"""苏宁式详情改造：核心参数表 + 实拍长图 + 购前须知(合规化6条) 的长详情 intro；
   10 项参数集；每商品 10 条评价(9×5星 + 1×4星 = 90% 好评率)"""
import json, random

CDN = "https://api.petsx.uk/files/goods"
random.seed(11)

GOODS = [
    ("云南小黄姜", "500g 装", "云南", "小黄姜", "蔬菜", "盒装"),
    ("水果黄瓜", "1kg 装", "山东", "水果黄瓜", "蔬菜", "袋装"),
    ("有机菠菜", "300g 盒装", "江苏", "菠菜", "蔬菜", "盒装"),
    ("赣南脐橙", "5 斤装", "江西赣州", "脐橙", "水果", "箱装"),
    ("海南香蕉", "2kg 把装", "海南", "香蕉", "水果", "把装"),
    ("红颜草莓", "300g 盒装", "辽宁丹东", "草莓", "水果", "盒装"),
    ("黑猪五花肉", "500g 冷鲜", "四川", "猪肉", "肉类", "真空袋装"),
    ("谷饲原切牛排", "200g 片装", "内蒙古", "牛肉", "肉类", "片装真空"),
    ("羔羊肉卷", "500g 卷装", "内蒙古", "羊肉", "肉类", "卷装"),
    ("散养土鸡蛋", "30 枚箱装", "湖北", "鸡蛋", "蛋类", "箱装"),
    ("三黄鸡整只", "约1kg 冷鲜", "广东", "鸡肉", "禽类", "袋装"),
    ("卤水老豆腐", "400g 盒装", "本地", "豆腐", "豆制品", "盒装"),
    ("三文鱼刺身段", "250g 冰鲜", "挪威", "三文鱼", "海鲜", "真空冰鲜"),
    ("鲜活鲈鱼", "约500g 条", "广东", "鲈鱼", "海鲜", "袋装"),
    ("带鱼中段", "500g 冷冻", "东海", "带鱼", "海鲜", "袋装"),
    ("厄瓜多尔白虾", "1kg 冷冻", "厄瓜多尔", "白虾", "虾类", "袋装"),
    ("鲜活梭子蟹", "500g 组", "浙江", "梭子蟹", "蟹类", "捆扎装"),
    ("蒜蓉粉丝扇贝", "6 只装", "山东", "扇贝", "贝类", "盒装"),
    ("五常长粒香米", "5kg 袋装", "黑龙江五常", "大米", "粮油", "袋装"),
    ("纯香调和油", "5L 桶装", "山东", "食用油", "粮油", "桶装"),
    ("雪花小麦粉", "2.5kg 袋装", "河南", "小麦粉", "粮油", "袋装"),
    ("零添加酿造酱油", "500ml 瓶装", "广东", "酱油", "调味品", "瓶装"),
    ("小磨芝麻香油", "250ml 瓶装", "河南", "香油", "调味品", "瓶装"),
    ("牛油火锅底料", "450g 块装", "重庆", "火锅底料", "调味品", "块装"),
    ("每日坚果混合装", "750g 礼盒", "混合产地", "混合坚果", "零食", "礼盒装"),
    ("蜜汁猪肉脯", "200g 袋装", "江苏靖江", "猪肉脯", "零食", "袋装"),
    ("零食大礼包", "整箱 30 包", "混合产地", "膨化糖果", "零食", "整箱装"),
    ("精酿原浆啤酒", "500ml×6 罐", "山东", "精酿啤酒", "酒水", "罐装"),
    ("饮用天然水", "550ml×24 瓶", "长白山", "饮用水", "饮料", "瓶装"),
    ("100% 果汁饮料", "1L×4 盒", "混合产地", "果汁", "饮料", "盒装"),
    ("老坛酸菜鱼", "450g 加热即食", "四川", "酸菜鱼", "预制菜", "盒装"),
    ("梅菜扣肉", "400g 加热即食", "广东", "梅菜扣肉", "预制菜", "盒装"),
    ("宫保鸡丁", "350g 加热即食", "四川", "宫保鸡丁", "预制菜", "盒装"),
    ("原切肥牛卷", "500g 涮煮", "内蒙古", "肥牛", "火锅食材", "卷装"),
    ("火锅丸子拼盘", "1kg 混装", "福建", "火锅丸子", "火锅食材", "袋装"),
    ("烧烤食材全家福", "12 串组", "混合产地", "烧烤串品", "烧烤食材", "串装"),
]

def cat_of(i): return (i - 1) // 6
CFG = [
    ("3 天（冷藏 0-4℃）", "0-4℃ 冷藏保存", "冷链配送"),
    ("5 天（冷藏 0-4℃）", "0-4℃ 冷藏保存", "冷链配送"),
    ("18 个月（-18℃ 冷冻）", "-18℃ 冷冻保存", "冷链配送"),
    ("常温 12 个月", "阴凉干燥避光保存", "普通快递"),
    ("常温 12 个月", "阴凉避光保存", "普通快递"),
    ("12 个月（-18℃ 冷冻）", "-18℃ 冷冻保存", "冷链配送"),
]
NOTICE = [
    "本店生鲜类商品不支持 7 天无理由退换货；如收到商品存在坏损、变质等质量问题，请在签收后 24 小时内拍照联系在线客服，我们将第一时间为您售后处理。",
    "下单前请仔细核对收货地址与联系电话，因信息有误导致无法派送或延误的，责任难以承担；偏远地区可能超出冷链配送范围，建议下单前先咨询客服确认。",
    "收到商品后请按商品属性及时冷藏或阴凉保存，妥善储存；因个人保存不当造成的品质问题，难以界定与赔付，敬请谅解。",
    "生鲜商品运输过程中存在自然水分流失，重量可能略有浮动；损耗在 5% 以内属正常范围，超出 5% 的我们将按实付金额比例赔付。",
    "商品发出后不支持拒收；如您对商品质量有任何疑问，请在签收后 24 小时内联系在线客服，我们竭诚为您解决。",
    "商品风味因人而异，单纯以个人口感为由的赔付请求难以支持，恳请理解；如属质量问题，我们绝不推诿，负责到底。",
]
NOTICE_HTML = (
    '<div style="background:#f5f5f5;border-radius:8px;padding:28px 30px;margin:20px 0;">'
    '<p style="text-align:center;font-size:26px;font-weight:bold;color:#e23a3a;margin:0 0 4px;">~ 购前须知 ~</p>'
    '<p style="text-align:center;margin:0 0 22px;"><span style="background:#e23a3a;color:#fff;border-radius:16px;padding:4px 18px;font-size:14px;">下单前请务必阅读以下内容</span></p>'
    + "".join(
        f'<div style="margin:14px 0;"><span style="display:inline-block;background:#e23a3a;color:#fff;border-radius:6px;padding:2px 10px;font-weight:bold;margin-right:10px;">{n}</span>'
        f'<span style="color:#333;font-size:15px;">{t}</span></div>'
        for n, t in enumerate(NOTICE, 1))
    + '<p style="text-align:center;color:#e23a3a;font-weight:bold;font-size:16px;margin-top:20px;">本店默认按商品属性冷链/普通快递发货，如对配送有特殊要求，下单前请与客服确认！</p></div>'
)
PROMISE_HTML = (
    '<div style="display:flex;justify-content:space-around;background:#fff7f2;border-radius:8px;padding:18px 10px;margin:20px 0;">'
    + "".join(f'<div style="text-align:center;"><p style="margin:0;font-size:22px;color:#e23a3a;font-weight:bold;">{ic}</p><p style="margin:4px 0 0;font-size:14px;color:#555;font-weight:bold;">{t}</p></div>'
              for ic, t in [("✓", "产地直采 极速配送"), ("✓", "层层质检 新鲜保障"), ("✓", "坏损包退 售后无忧")])
    + "</div>"
)

COMMENTS = [
    "食材很新鲜，包装严实，冰袋都没化，好评！", "第二次回购了，家人都说好，做法简单味道正。",
    "物流速度很快，早上下单晚上就到，新鲜度满分。", "分量足，性价比高，比超市划算太多。",
    "包装干净整洁，日期新鲜，吃着放心。", "味道很正，做出来全家都爱吃，会一直回购。",
    "客服态度好，有问题秒回，购物体验很棒。", "冷链配送很给力，收到时还是冰的，品质有保障。",
    "个头均匀，品相好，朋友看了也来下单了。", "老客户了，品质一直稳定，值得信赖。",
    "做火锅、家宴都合适，一次买了好几份。", "口感很棒，孩子特别爱吃，推荐给同事了。",
    "出餐快还省事，加班回来几分钟就是一顿饭。", "真空包装完好，没有漏液，细节满分。",
    "颜色新鲜、没有坏损，比菜市场买的还水灵。", "份量实在，没有缺斤短两，好评。",
    "囤货必备，活动价入手特别划算。", "冰箱囤了三份，一周的伙食都解决了。",
    "洗切配都省了，厨房小白也能做出硬菜。", "开袋香气十足，馋哭隔壁小孩。",
    "顺丰冷链次日达，服务体验一流。", "炖汤特别鲜，全家喝光光。",
    "复购第三次，品质始终如一。", "给爸妈买的，他们夸会买东西了。",
]
NAMES = ["食客老张", "爱吃的小鹿", "元气满满", "深夜食堂长", "Sunny日常", "橘子汽水", "干饭第一名", "柠檬不酸",
         "大厨小白", "辣不加钱", "小确幸", "糖醋排骨侠", "奶茶三分甜", "煲剧小能手", "早起的鸟儿", "夏天的风",
         "肉肉爱好者", "厨房终结者", "一口一个梨", "元气早餐机"]

sql = ["SET NAMES utf8mb4;",
       "DELETE FROM li_member_evaluation WHERE id > 7500000000000000000 AND id < 7600000000000000000;",
       "CREATE TEMPORARY TABLE slot4 AS SELECT id, ROW_NUMBER() OVER (ORDER BY id) rn FROM li_goods WHERE delete_flag=b'0';"]

for i, (name, spec, origin, variety, cat_name, pack) in enumerate(GOODS, 1):
    shelf_life, storage, shipping = CFG[cat_of(i)]
    # ---------- 10 项参数（苏宁式） ----------
    params = [
        {"paramId": f"c{i}01", "paramName": "类别", "paramValue": cat_name, "isIndex": 1},
        {"paramId": f"c{i}02", "paramName": "品种", "paramValue": variety, "isIndex": 1},
        {"paramId": f"c{i}03", "paramName": "国产/进口", "paramValue": "国产" if origin not in ("挪威", "厄瓜多尔") else "进口", "isIndex": 1},
        {"paramId": f"c{i}04", "paramName": "产地", "paramValue": origin, "isIndex": 1},
        {"paramId": f"c{i}05", "paramName": "包装", "paramValue": pack, "isIndex": 0},
        {"paramId": f"c{i}06", "paramName": "净含量", "paramValue": spec, "isIndex": 1},
        {"paramId": f"c{i}07", "paramName": "保质期", "paramValue": shelf_life, "isIndex": 0},
        {"paramId": f"c{i}08", "paramName": "储存方式", "paramValue": storage, "isIndex": 0},
        {"paramId": f"c{i}09", "paramName": "配送方式", "paramValue": shipping, "isIndex": 0},
        {"paramId": f"c{i}10", "paramName": "品牌", "paramValue": "PetSX 甄选", "isIndex": 0},
    ]
    pj = json.dumps(params, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
    sql.append(f"UPDATE li_goods SET params='{pj}', comment_num=10, update_time=NOW(6) WHERE id=(SELECT id FROM slot4 WHERE rn={i});")

    # ---------- 苏宁式长详情 intro ----------
    rows = ""
    for a in range(0, 10, 2):
        l, r = params[a], params[a + 1]
        rows += (f'<tr><td style="border:1px solid #e5e5e5;padding:8px 14px;background:#fafafa;width:110px;color:#666;">{l["paramName"]}</td>'
                 f'<td style="border:1px solid #e5e5e5;padding:8px 14px;">{l["paramValue"]}</td>'
                 f'<td style="border:1px solid #e5e5e5;padding:8px 14px;background:#fafafa;width:110px;color:#666;">{r["paramName"]}</td>'
                 f'<td style="border:1px solid #e5e5e5;padding:8px 14px;">{r["paramValue"]}</td></tr>')
    core = ('<div style="margin:0 0 18px;">'
            '<p style="background:#f5f5f5;padding:10px 16px;font-weight:bold;font-size:16px;margin:0;">核心参数</p>'
            f'<table style="border-collapse:collapse;font-size:14px;width:100%;">{rows}</table></div>')
    imgs = "".join(f'<p style="margin:14px 0;"><img src="{CDN}/r{i:02d}_{n}.jpg" style="width:100%;display:block;border-radius:6px;"/></p>' for n in range(1, 5))
    intro = ('<div style="max-width:790px;">' + core + imgs + PROMISE_HTML + NOTICE_HTML +
             '<p style="color:#999;font-size:12px;text-align:center;">PetSX 甄选 · 品质餐饮 · 售后无忧</p></div>')
    intro_esc = intro.replace("\\", "\\\\").replace("'", "''")
    sql.append(f"UPDATE li_goods SET intro='{intro_esc}', update_time=NOW(6) WHERE id=(SELECT id FROM slot4 WHERE rn={i});")

    # ---------- 评价 10 条（9×5星 + 1×4星） ----------
    picks = random.sample(range(len(COMMENTS)), 10)
    for n in range(10):
        g = 4 if n == 9 else 5   # 1 条 4 星
        cn = NAMES[(i * 7 + n * 3) % len(NAMES)]
        content = COMMENTS[picks[n]]
        dsc = g; srv = 5 if g == 5 else 4; dlv = 5
        eid = 7600000000000000000 + (i - 1) * 10 + n
        sql.append(
            f"INSERT INTO li_member_evaluation (id, create_by, create_time, delete_flag, content, goods_id, goods_image, goods_name, grade, have_image, member_name, order_no, reply, status, top, delivery_score, description_score, service_score, store_id, store_name) "
            f"SELECT {eid}, 'admin', NOW(6) - INTERVAL {random.randint(1, 20)} DAY, b'0', '{content}', g.id, g.thumbnail, g.goods_name, {g}, 0, '{cn}', CONCAT('SN{i:02d}{n:02d}'), '感谢您的认可，期待再次光临！', 'PASS', 0, {dlv}, {dsc}, {srv}, g.store_id, g.store_name FROM li_goods g JOIN slot4 ON g.id=slot4.id WHERE slot4.rn={i};"
        )

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\apply_suning_detail.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")
print(f"SQL 完成：{len(sql)} 条（36 长详情 + 36 参数集 + 360 评价）")
