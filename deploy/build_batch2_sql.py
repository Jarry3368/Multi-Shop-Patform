# -*- coding: utf-8 -*-
"""第二批 48 新商品入库 SQL：li_goods + 3规格SKU + 相册4张 + params + intro(核心参数+购前须知) + 评价10条"""
import json, random, os

CDN = "https://api.petsx.uk/files/goods"
random.seed(99)

# (词, 分类二级id, 基础价, 规格三元组, 产地, 品种/类别, 包装)
W = [
    ("西红柿", "9100000000000000101", 7.9, ("500g 家常装", "1kg 标准装", "2kg 家庭装"), "山东", "西红柿", "盒装"),
    ("土豆", "9100000000000000101", 5.9, ("1kg 家常装", "2.5kg 标准装", "5kg 家庭装"), "内蒙古", "土豆", "袋装"),
    ("西兰花", "9100000000000000101", 9.9, ("300g 单颗", "500g 精选装", "1kg 家庭装"), "云南", "西兰花", "盒装"),
    ("胡萝卜", "9100000000000000101", 4.9, ("500g 家常装", "1kg 标准装", "2.5kg 家庭装"), "福建", "胡萝卜", "袋装"),
    ("苹果", "9100000000000000102", 15.9, ("1.5kg 家常装", "3kg 标准装", "5kg 礼盒装"), "陕西洛川", "红富士", "箱装"),
    ("水蜜桃", "9100000000000000102", 19.9, ("1kg 家常装", "2kg 标准装", "3kg 礼盒装"), "江苏无锡", "水蜜桃", "盒装"),
    ("猕猴桃", "9100000000000000102", 16.9, ("6 粒装", "12 粒装", "24 粒整箱"), "四川蒲江", "红心猕猴桃", "盒装"),
    ("芒果", "9100000000000000102", 18.8, ("1kg 家常装", "2kg 标准装", "3kg 家庭装"), "海南", "大芒果", "箱装"),
    ("牛腩", "9100000000000000103", 39.9, ("500g 冷鲜", "1kg 家庭装", "1.5kg 宴席装"), "内蒙古", "牛腩", "袋装"),
    ("猪排骨", "9100000000000000103", 45.9, ("500g 冷鲜", "1kg 家庭装", "1.5kg 宴席装"), "四川", "猪肋排", "袋装"),
    ("羊肉", "9100000000000000103", 42.9, ("500g 冷鲜", "1kg 家庭装", "1.5kg 宴席装"), "内蒙古", "羔羊肉", "袋装"),
    ("猪蹄", "9100000000000000103", 35.8, ("500g 冷鲜", "1kg 家庭装", "1.5kg 宴席装"), "四川", "猪蹄", "袋装"),
    ("鸭蛋", "9100000000000000104", 19.9, ("10 枚装", "20 枚箱装", "40 枚整箱"), "高邮", "麻鸭蛋", "箱装"),
    ("鸡翅", "9100000000000000104", 25.9, ("500g 冷鲜", "1kg 家庭装", "1.5kg 烧烤装"), "山东", "鸡中翅", "袋装"),
    ("鸡爪", "9100000000000000104", 22.9, ("500g 冷鲜", "1kg 家庭装", "1.5kg 卤味装"), "山东", "鸡爪", "袋装"),
    ("香干", "9100000000000000104", 6.9, ("250g 盒装", "500g 家庭装", "1kg 门店装"), "本地", "香干", "袋装"),
    ("黄花鱼", "9100000000000000105", 28.9, ("400g 条装", "600g 条装", "1kg 条装"), "东海", "大黄鱼", "袋装"),
    ("鳕鱼", "9100000000000000105", 32.9, ("300g 段装", "500g 段装", "1kg 家庭装"), "深海", "银鳕鱼", "袋装"),
    ("鲫鱼", "9100000000000000105", 15.9, ("约300g 条", "约500g 条", "约750g 条"), "淡水养殖", "鲫鱼", "袋装"),
    ("龙利鱼", "9100000000000000105", 26.9, ("250g 柳装", "500g 柳装", "1kg 家庭装"), "越南", "龙利鱼柳", "袋装"),
    ("基围虾", "9100000000000000106", 36.9, ("500g 冷冻", "1kg 家庭装", "2kg 囤货装"), "广东", "基围虾", "袋装"),
    ("大闸蟹", "9100000000000000106", 49.9, ("公蟹4只组", "母蟹4只组", "8 只对蟹组"), "江苏", "大闸蟹", "礼盒装"),
    ("生蚝", "9100000000000000106", 29.9, ("6 只装", "12 只装", "24 只整箱"), "广东湛江", "生蚝", "箱装"),
    ("鱿鱼", "9100000000000000106", 18.9, ("400g 袋装", "750g 袋装", "1.5kg 家庭装"), "东海", "鱿鱼", "袋装"),
    ("挂面", "9100000000000000107", 9.9, ("500g 袋装", "1kg 家庭装", "2.5kg 整箱"), "河北", "挂面", "袋装"),
    ("糯米", "9100000000000000107", 12.9, ("1kg 袋装", "2.5kg 标准装", "5kg 家庭装"), "东北", "圆糯米", "袋装"),
    ("玉米油", "9100000000000000107", 49.9, ("1.8L 桶装", "3L 桶装", "5L 家庭桶"), "山东", "玉米油", "桶装"),
    ("荞麦面", "9100000000000000107", 13.9, ("400g 袋装", "800g 标准装", "1.6kg 家庭装"), "内蒙古", "荞麦挂面", "袋装"),
    ("蚝油", "9100000000000000108", 9.9, ("520g 瓶装", "715g 家庭瓶", "1kg 餐饮装"), "广东", "蚝油", "瓶装"),
    ("豆瓣酱", "9100000000000000108", 11.9, ("300g 瓶装", "500g 家庭瓶", "1kg 餐饮装"), "四川郫县", "豆瓣酱", "瓶装"),
    ("番茄酱", "9100000000000000108", 8.9, ("200g 袋装", "500g 家庭装", "1kg 餐饮装"), "新疆", "番茄酱", "袋装"),
    ("花椒", "9100000000000000108", 17.9, ("50g 罐装", "100g 袋装", "250g 家庭装"), "四川汉源", "汉源花椒", "袋装"),
    ("薯片", "9100000000000000109", 7.9, ("单罐装", "3 罐组合", "6 罐整箱"), "混合产地", "薯片", "罐装"),
    ("饼干", "9100000000000000109", 12.9, ("单盒装", "3 盒组合", "6 盒整箱"), "混合产地", "苏打饼干", "盒装"),
    ("开心果", "9100000000000000109", 29.9, ("200g 袋装", "500g 家庭装", "1kg 囤货装"), "混合产地", "开心果", "袋装"),
    ("牛肉干", "9100000000000000109", 34.9, ("100g 袋装", "250g 家庭装", "500g 囤货装"), "内蒙古", "风干牛肉干", "袋装"),
    ("可乐", "9100000000000000110", 22.9, ("330ml×6 罐", "330ml×12 罐", "500ml×24 瓶"), "混合产地", "碳酸饮料", "箱装"),
    ("红茶", "9100000000000000110", 19.9, ("100g 罐装", "250g 家庭装", "500g 惠享装"), "福建", "红茶", "罐装"),
    ("白酒", "9100000000000000110", 59.9, ("500ml 单瓶", "500ml×2 瓶", "500ml×4 整箱"), "四川", "浓香型白酒", "瓶装"),
    ("椰汁", "9100000000000000110", 24.9, ("245ml×6 罐", "245ml×12 罐", "1L×6 大瓶"), "海南", "椰子汁", "箱装"),
    ("鱼香肉丝", "9100000000000000111", 17.9, ("300g 单人份", "500g 标准份", "1kg 家庭份"), "四川", "鱼香肉丝", "盒装"),
    ("狮子头", "9100000000000000111", 25.9, ("4 粒装", "8 粒家庭装", "16 粒宴席装"), "江苏", "红烧狮子头", "盒装"),
    ("糖醋里脊", "9100000000000000111", 19.9, ("300g 单人份", "500g 标准份", "1kg 家庭份"), "浙江", "糖醋里脊", "盒装"),
    ("小炒黄牛肉", "9100000000000000111", 29.9, ("300g 单人份", "500g 标准份", "1kg 家庭份"), "湖南", "小炒黄牛肉", "盒装"),
    ("羊肉串", "9100000000000000112", 24.9, ("6 串装", "12 串家庭装", "24 串派对装"), "内蒙古", "羊肉串", "袋装"),
    ("鸭血", "9100000000000000112", 8.9, ("300g 盒装", "500g 家庭装", "1kg 门店装"), "本地", "鸭血", "盒装"),
    ("豆腐皮", "9100000000000000112", 9.9, ("300g 袋装", "600g 家庭装", "1.2kg 门店装"), "本地", "豆腐皮", "袋装"),
    ("烤鱼", "9100000000000000112", 39.9, ("500g 单人烤", "800g 双人份", "1.2kg 家庭份"), "混合产地", "调味烤鱼", "袋装"),
]

STORAGE = {
    101: ("3 天（冷藏）", "冷藏保存"), 102: ("7 天（冷藏）", "阴凉避光保存"),
    103: ("2 天（冷藏）", "0-4℃ 冷藏"), 104: ("7 天（冷藏）", "冷藏保存"),
    105: ("2 天（冰鲜）", "0-4℃ 冰鲜保存"), 106: ("2 天（冰鲜）", "0-4℃ 冰鲜保存"),
    107: ("常温 12 个月", "阴凉干燥保存"), 108: ("常温 18 个月", "阴凉干燥保存"),
    109: ("常温 9 个月", "阴凉干燥保存"), 110: ("常温 12-18 个月", "阴凉避光保存"),
    111: ("12 个月（冷冻）", "-18℃ 冷冻保存"), 112: ("6 个月（冷冻）", "-18℃ 冷冻保存"),
}
SHIPPING = {c: ("冷链配送" if c in (101, 102, 103, 104, 105, 106, 111, 112) else "普通快递") for c in range(101, 113)}
L1_BY_L2 = {}
for l2 in ["9100000000000000101", "9100000000000000102"]: L1_BY_L2[l2] = "9100000000000000001"
for l2 in ["9100000000000000103", "9100000000000000104"]: L1_BY_L2[l2] = "9100000000000000002"
for l2 in ["9100000000000000105", "9100000000000000106"]: L1_BY_L2[l2] = "9100000000000000003"
for l2 in ["9100000000000000107", "9100000000000000108"]: L1_BY_L2[l2] = "9100000000000000004"
for l2 in ["9100000000000000109", "9100000000000000110"]: L1_BY_L2[l2] = "9100000000000000005"
for l2 in ["9100000000000000111", "9100000000000000112"]: L1_BY_L2[l2] = "9100000000000000006"
L1_IMG = {"9100000000000000001": "c01", "9100000000000000002": "c02", "9100000000000000003": "c03",
          "9100000000000000004": "c04", "9100000000000000005": "c05", "9100000000000000006": "c06"}

COMMENTS = [
    "食材很新鲜，包装严实，好评！", "第二次回购了，家人都说好。", "物流速度很快，新鲜度满分。",
    "分量足，性价比高，比超市划算。", "包装干净整洁，日期新鲜。", "味道很正，全家都爱吃。",
    "客服态度好，有问题秒回。", "冷链配送很给力，品质有保障。", "个头均匀，品相好。",
    "老客户了，品质始终稳定。", "一次买了好几份，囤货必备。", "孩子特别爱吃，推荐给同事。",
    "开袋即食很方便，加班救星。", "真空包装完好，细节满分。", "色泽新鲜，没有坏损。",
    "份量实在，不缺斤短两。", "活动价入手特别划算。", "冰箱囤了三份，一周伙食解决。",
    "厨房小白也能做出硬菜。", "香气十足，馋哭隔壁小孩。", "次日达，服务体验一流。",
    "炖汤特别鲜，全家喝光光。", "复购第三次，品质如一。", "给爸妈买的，他们夸会买东西。",
]
NAMES = ["食客老张", "爱吃的小鹿", "元气满满", "深夜食堂长", "Sunny日常", "橘子汽水", "干饭第一名", "柠檬不酸",
         "大厨小白", "辣不加钱", "小确幸", "糖醋排骨侠", "奶茶三分甜", "煲剧小能手", "早起的鸟儿", "夏天的风",
         "肉肉爱好者", "厨房终结者", "一口一个梨", "元气早餐机", "深夜放毒", "菜场常客", "厨房游击队", "五星好评侠"]

NOTICE = [
    "本店生鲜类商品不支持 7 天无理由退换货；如收到商品存在坏损、变质等质量问题，请在签收后 24 小时内拍照联系在线客服，我们将第一时间为您售后处理。",
    "下单前请仔细核对收货地址与联系电话，因信息有误导致无法派送或延误的，责任难以承担；偏远地区可能超出冷链配送范围，建议下单前先咨询客服确认。",
    "收到商品后请按商品属性及时冷藏或阴凉保存，妥善储存；因个人保存不当造成的品质问题，难以界定与赔付，敬请谅解。",
    "生鲜商品运输过程中存在自然水分流失，重量可能略有浮动；损耗在 5% 以内属正常范围，超出 5% 的我们将按实付金额比例赔付。",
    "商品发出后不支持拒收；如您对商品质量有任何疑问，请在签收后 24 小时内联系在线客服，我们竭诚为您解决。",
    "商品风味因人而异，单纯以个人口感为由的赔付请求难以支持，恳请理解；如属质量问题，我们绝不推诿，负责到底。",
]
PROMISE = ('<div style="display:flex;justify-content:space-around;background:#fff7f2;border-radius:8px;padding:18px 10px;margin:20px 0;">'
           + "".join(f'<div style="text-align:center;"><p style="margin:0;font-size:22px;color:#e23a3a;font-weight:bold;">✓</p><p style="margin:4px 0 0;font-size:14px;color:#555;font-weight:bold;">{t}</p></div>'
                     for ic, t in [("✓", "产地直采 极速配送"), ("✓", "层层质检 新鲜保障"), ("✓", "坏损包退 售后无忧")]) + "</div>")
NOTICE_HTML = (
    '<div style="background:#f5f5f5;border-radius:8px;padding:28px 30px;margin:20px 0;">'
    '<p style="text-align:center;font-size:26px;font-weight:bold;color:#e23a3a;margin:0 0 4px;">~ 购前须知 ~</p>'
    '<p style="text-align:center;margin:0 0 22px;"><span style="background:#e23a3a;color:#fff;border-radius:16px;padding:4px 18px;font-size:14px;">下单之前请务必阅读以下内容</span></p>'
    + "".join(f'<div style="margin:14px 0;"><span style="display:inline-block;background:#e23a3a;color:#fff;border-radius:6px;padding:2px 10px;font-weight:bold;margin-right:10px;">{n}</span>'
              f'<span style="color:#333;font-size:15px;">{t}</span></div>' for n, t in enumerate(NOTICE, 1))
    + '<p style="text-align:center;color:#e23a3a;font-weight:bold;font-size:16px;margin-top:20px;">本店默认按商品属性冷链/普通快递发货，如对配送有特殊要求，下单前请与客服确认！</p></div>')

STORE_ID = "1376369067769724928"
STORE_NAME = "PetSX 甄选"

sql = ["SET NAMES utf8mb4;", "DELETE FROM li_member_evaluation WHERE id BETWEEN 7800000000000001000 AND 7800000000000005999;", "DELETE FROM li_goods_gallery WHERE id BETWEEN 7900000000000000001 AND 7900000000000000499;", "DELETE FROM li_goods WHERE id BETWEEN 9200000000000000001 AND 9200000000000000099;", "DELETE FROM li_goods_sku WHERE goods_id BETWEEN 9200000000000000001 AND 9200000000000000099;"]

for k, (kw, l2, base, tiers, origin, variety, pack) in enumerate(W):
    idx = 37 + k                       # 商品图编号 r37-r84
    gid = 9200000000000000000 + k + 1  # goods id
    l1 = L1_BY_L2[l2]
    path = f"{l1},{l2}"
    shelf, storage = STORAGE[int(l2[-3:])]
    shipping = SHIPPING[int(l2[-3:])]
    cat_img = f"{CDN}/{L1_IMG[l1]}.png"
    # ---------- SPU ----------
    params = [
        {"paramId": f"b{k+1}01", "paramName": "类别", "paramValue": variety, "isIndex": 1},
        {"paramId": f"b{k+1}02", "paramName": "品种", "paramValue": variety, "isIndex": 1},
        {"paramId": f"b{k+1}03", "paramName": "产地", "paramValue": origin, "isIndex": 1},
        {"paramId": f"b{k+1}04", "paramName": "包装", "paramValue": pack, "isIndex": 0},
        {"paramId": f"b{k+1}05", "paramName": "保质期", "paramValue": shelf, "isIndex": 0},
        {"paramId": f"b{k+1}06", "paramName": "储存方式", "paramValue": storage, "isIndex": 0},
        {"paramId": f"b{k+1}07", "paramName": "配送方式", "paramValue": shipping, "isIndex": 0},
        {"paramId": f"b{k+1}08", "paramName": "品牌", "paramValue": "PetSX 甄选", "isIndex": 0},
    ]
    pj = json.dumps(params, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
    point = f"{origin}直供 品质精选"
    name = f"{kw} {tiers[1]} {point} 新鲜速达"
    qty = random.randint(88, 500)
    gcols = ("id, create_by, create_time, delete_flag, update_by, update_time, goods_name, category_path, price, cost, original, "
             "quantity, thumbnail, small, big, selling_point, intro, params, sn, auth_flag, market_enable, recommend, comment_num, "
             "buy_count, grade, goods_unit, store_id, store_name")
    gvals = (f"{gid}, 'admin', NOW(6), b'0', 'admin', NOW(6), '{name}', '{path}', {base}, {round(base*0.7,2)}, {round(base*1.25,2)}, "
             f"{qty}, '{CDN}/r{idx:02d}_1.jpg', '{CDN}/r{idx:02d}_1.jpg', '{CDN}/r{idx:02d}_1.jpg', '{point}', '', '{pj}', "
             f"'PETSXB{k+1:03d}', 'PASS', 'UPPER', {1 if k % 4 == 0 else 0}, 10, {random.randint(20, 300)}, 5, '件', {STORE_ID}, '{STORE_NAME}'")
    sql.append(f"INSERT INTO li_goods ({gcols}) VALUES ({gvals});")
    # ---------- 3 规格 SKU ----------
    tiers_p = [round(max(0.9, base*0.55//1 + 0.9), 2), base, round(base*1.85//1 + 0.9, 2)]
    sku_json = []
    for v in range(3):
        sid = 7800000000000000000 + k * 3 + v + 1
        p = tiers_p[v]
        spec_word = tiers[v]
        sku_name = f"{kw} {spec_word}"
        sku_json.append({"id": str(sid), "price": p, "quantity": random.randint(66, 400),
                         "specValues": [{"specName": "规格", "specValue": spec_word}]})
        sql.append(
            f"INSERT INTO li_goods_sku (id, create_by, create_time, delete_flag, goods_id, goods_name, specs, category_path, price, cost, "
            f"quantity, thumbnail, small, big, selling_point, sn, auth_flag, market_enable, store_id, store_name, grade, recommend) "
            f"VALUES ({sid}, 'admin', NOW(6), b'0', {gid}, '{sku_name}', '{json.dumps({'规格': spec_word}, ensure_ascii=False)}', '{path}', {p}, "
            f"{round(p*0.7,2)}, {random.randint(30,200)}, '{CDN}/r{idx:02d}_1.jpg', '{CDN}/r{idx:02d}_1.jpg', '{CDN}/r{idx:02d}_1.jpg', "
            f"'{point}', 'PETSXB{k+1:03d}S{v+1}', 'PASS', 'UPPER', {STORE_ID}, '{STORE_NAME}', 5, 0);"
        )
    spj = json.dumps(sku_json, ensure_ascii=False).replace("'", "''")
    # ---------- 相册 4 张 ----------
    for n in range(1, 5):
        u = f"{CDN}/r{idx:02d}_{n}.jpg"
        sql.append(f"INSERT INTO li_goods_gallery (id, create_by, goods_id, is_default, original, small, sort, thumbnail) "
                   f"VALUES ({7900000000000000000 + k*10 + n}, 'admin', {gid}, b'{1 if n==1 else 0}', '{u}', '{u}', {n}, '{u}');")
    # ---------- intro ----------
    imgs_html = "".join(f'<p style="margin:14px 0;"><img src="{CDN}/r{idx:02d}_{n}.jpg" style="width:100%;display:block;border-radius:6px;"/></p>' for n in range(1, 5))
    rows = ""
    pp = params[:6]
    for a in range(0, 6, 2):
        l, r = pp[a], pp[a+1]
        rows += (f'<tr><td style="border:1px solid #e5e5e5;padding:8px 14px;background:#fafafa;width:110px;color:#666;">{l["paramName"]}</td>'
                 f'<td style="border:1px solid #e5e5e5;padding:8px 14px;">{l["paramValue"]}</td>'
                 f'<td style="border:1px solid #e5e5e5;padding:8px 14px;background:#fafafa;width:110px;color:#666;">{r["paramName"]}</td>'
                 f'<td style="border:1px solid #e5e5e5;padding:8px 14px;">{r["paramValue"]}</td></tr>')
    core = ('<div style="margin:0 0 18px;"><p style="background:#f5f5f5;padding:10px 16px;font-weight:bold;font-size:16px;margin:0;">核心参数</p>'
            f'<table style="border-collapse:collapse;font-size:14px;width:100%;">{rows}</table></div>')
    intro = ('<div style="max-width:790px;">' + core + imgs_html + PROMISE + NOTICE_HTML +
             '<p style="color:#999;font-size:12px;text-align:center;">PetSX 甄选 · 品质餐饮 · 售后无忧</p></div>')
    intro_esc = intro.replace("\\", "\\\\").replace("'", "''")
    sql.append(f"UPDATE li_goods SET intro='{intro_esc}' WHERE id={gid};")
    # ---------- 评价 10 条 ----------
    picks = random.sample(range(len(COMMENTS)), 10)
    for n in range(10):
        g = 4 if n == 9 else 5
        cn = NAMES[(k * 5 + n) % len(NAMES)]
        eid = 7800000000000001000 + k * 10 + n
        sku_id = 7800000000000000000 + k * 3 + 1
        sql.append(
            f"INSERT INTO li_member_evaluation (id, create_by, create_time, delete_flag, content, goods_id, goods_image, goods_name, grade, "
            f"have_image, member_name, order_no, reply, status, delivery_score, description_score, service_score, store_id, store_name, sku_id) "
            f"SELECT {eid}, 'admin', NOW(6) - INTERVAL {random.randint(1,20)} DAY, b'0', '{COMMENTS[picks[n]]}', g.id, g.thumbnail, g.goods_name, {g}, 0, "
            f"'{cn}', CONCAT('SNB{k:02d}{n:02d}'), '感谢您的认可，期待再次光临！', 'OPEN', {g if g==5 else 4}, {g}, 5, g.store_id, g.store_name, {sku_id} "
            f"FROM li_goods g WHERE g.id={gid};"
        )

# 装修"猜你喜欢"扩充：追加新商品 15 条中的若干
# （保持现有 15 条不动，避免复杂 JSON 重写；新商品通过分类页可浏览）

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\apply_batch2.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")
print(f"SQL 完成：{len(sql)} 条（48 新商品全量数据）")
