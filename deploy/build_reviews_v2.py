# -*- coding: utf-8 -*-
"""全站评价重生成 v2：84 商品 × 随机 5-10 条，全部 5 星好评，评语按子类定制嵌入商品名"""
import json, random, subprocess

random.seed(20261130)
STORE_NAME = "PetSX 甄选"
CDN = "https://api.petsx.uk/files/goods"

NAMES = ["食客老张", "爱吃的小鹿", "元气满满", "深夜食堂长", "Sunny日常", "橘子汽水", "干饭第一名", "柠檬不酸",
         "大厨小白", "辣不加钱", "小确幸", "糖醋排骨侠", "奶茶三分甜", "煲剧小能手", "早起的鸟儿", "夏天的风",
         "肉肉爱好者", "厨房终结者", "一口一个梨", "元气早餐机", "深夜放毒", "菜场常客", "厨房游击队", "五星好评侠"]
REPLY = ["感谢您的认可，期待再次光临！", "谢谢亲的支持，我们会继续保持品质！", "收到好评啦，祝您生活愉快！"]
GENS = ["食材很新鲜", "第二次回购了", "物流速度很快", "包装很严实", "客服态度好",
        "老客户了", "收到就吃了", "家里人都说好", "朋友看了也下单", "囤货必备",
        "厨房小白友好", "这价格很值", "日期很新", "比线下超市强多了", "第一次买就惊艳"]
NOTICE = [
    "本店生鲜类商品不支持 7 天无理由退换货；如收到商品存在坏损、变质等质量问题，请在签收后 24 小时内拍照联系在线客服，我们将第一时间为您售后处理。",
    "下单前请仔细核对收货地址与联系电话，因信息有误导致无法派送或延误的，责任难以承担；偏远地区可能超出冷链配送范围，建议下单前先咨询客服确认。",
    "收到商品后请按商品属性及时冷藏或阴凉保存，妥善储存；因个人保存不当造成的品质问题，难以界定与赔付，敬请谅解。",
    "生鲜商品运输过程中存在自然水分流失，重量可能略有浮动；损耗在 5% 以内属正常范围，超出 5% 的我们将按实付金额比例赔付。",
    "商品发出后不支持拒收；如您对商品质量有任何疑问，请在签收后 24 小时内联系在线客服，我们竭诚为您解决。",
    "商品风味因人而异，单纯以个人口感为由的赔付请求难以支持，恳请理解；如属质量问题，我们绝不推诿，负责到底。",
]

STYLE = {
    "101": {"fresh": ["很新鲜", "水灵灵的", "刚到货还带着露水", "品相特别好", "一掐就出水"],
            "taste": ["口感清甜", "脆嫩爽口", "没有老筋", "味道纯正"],
            "scene": ["清炒特别香", "凉拌一绝", "做汤很鲜", "给孩子做辅食很放心"]},
    "102": {"fresh": ["个头饱满", "果子新鲜", "没有一颗坏果", "熟得刚刚好"],
            "taste": ["香甜多汁", "一口爆汁", "酸甜比例刚好", "果香浓郁"],
            "scene": ["饭后水果必吃", "榨汁特别好喝", "孩子一口气吃了俩", "送人也有面子"]},
    "103": {"fresh": ["肉色红润", "没有异味", "冰鲜到位", "刀工整齐"],
            "taste": ["肉质紧实", "肥瘦相间", "不柴不腥", "一口爆汁"],
            "scene": ["红烧一绝", "炖汤浓郁", "煎牛排外焦里嫩", "涮火锅刚好"]},
    "104": {"fresh": ["蛋壳干净", "个头均匀", "蛋黄橙红", "没有破损"],
            "taste": ["蛋香浓郁", "嫩滑无腥味", "煮出来满屋飘香", "卤过更入味"],
            "scene": ["早餐水煮蛋必备", "炒蛋特别香", "做蛋糕完美"]},
    "105": {"fresh": ["鱼眼清亮", "鳃色鲜红", "冰鲜到位", "处理得很干净"],
            "taste": ["肉质蒜瓣状", "清蒸特别鲜", "没有土腥味", "细嫩无刺"],
            "scene": ["清蒸淋热油绝了", "炖奶汤又白又鲜", "做刺身口感一流"]},
    "106": {"fresh": ["只只鲜活", "膏黄饱满", "虾壳透亮", "分量十足"],
            "taste": ["Q 弹饱满", "鲜甜弹牙", "肉质细嫩", "膏香浓郁"],
            "scene": ["白灼蘸姜醋一绝", "蒜蓉蒸满屋香", "香辣炒蟹下饭"]},
    "107": {"fresh": ["米粒晶莹", "粉质细腻", "无杂质", "包装完好"],
            "taste": ["米香绵长", "筋道爽滑", "麦香浓郁", "煮出来锅气十足"],
            "scene": ["蒸米饭粒粒分明", "擀面条特别筋道", "包饺子不破皮"]},
    "108": {"fresh": ["色泽红亮", "酱香浓郁", "无沉淀", "瓶封完好"],
            "taste": ["咸鲜回甘", "香而不呛", "麻香纯正", "提味一绝"],
            "scene": ["炒菜提鲜神器", "蘸料灵魂", "炖肉上色一绝"]},
    "109": {"fresh": ["包装完整", "日期新鲜", "没有碎渣", "独立小包方便"],
            "taste": ["酥脆掉渣", "甜而不腻", "嚼劲十足", "坚果新鲜没有哈喇味"],
            "scene": ["追剧必备", "办公室下午茶", "给孩子的零食首选"]},
    "110": {"fresh": ["包装完好", "生产日期近", "没有漏液", "冰镇后更爽"],
            "taste": ["气泡充足", "清爽解腻", "回甘明显", "香气纯正"],
            "scene": ["配火锅绝了", "聚餐必备", "烧烤搭档"]},
    "111": {"fresh": ["料包齐全", "真空完好", "分量扎实", "加热后满屋香"],
            "taste": ["酸辣开胃", "肥而不腻", "和饭店一个味", "汤汁浓郁"],
            "scene": ["十分钟上桌", "加班救星", "懒人福音"]},
    "112": {"fresh": ["串串整齐", "腌制入味", "没有化冻痕迹", "分量实在"],
            "taste": ["烤完外焦里嫩", "丸子Q弹", "涮煮不散", "麻辣过瘾"],
            "scene": ["空气炸锅 10 分钟搞定", "炭火一烤满院香", "朋友聚会必备"]},
}
FALLBACK = {"fresh": ["品质很好", "很满意"], "taste": ["味道好", "口感佳"], "scene": ["值得回购"]}

def style_of(name, cat_path):
    return STYLE.get(cat_path.split(",")[-1] if cat_path else "", FALLBACK)

raw = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
    '/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N -e '
    '"SELECT g.id, g.goods_name, IFNULL(g.category_path,\'\'), IFNULL(g.thumbnail,\'\'), g.store_id, s.id FROM li_goods g '
    'JOIN li_goods_sku s ON s.goods_id=g.id AND s.delete_flag=0 WHERE g.delete_flag=b\'0\' ORDER BY g.id;" 2>/dev/null'],
    capture_output=True).stdout.decode('utf-8', 'ignore').strip()

goods = {}
for line in raw.split("\n"):
    if not line.strip():
        continue
    parts = line.split("\t")
    gid = parts[0]
    g = goods.setdefault(gid, {"name": parts[1], "cpath": parts[2], "thumb": parts[3],
                               "sid": parts[4], "sname": STORE_NAME, "skus": []})
    g["skus"].append(parts[5])

print(f"商品总数: {len(goods)}")

sql = ["SET NAMES utf8mb4;",
       "DELETE FROM li_member_evaluation WHERE id >= 7500000000000000000 AND id < 8000000000000000000;"]

EID = 8000000000000000000
for gid, info in goods.items():
    st = style_of(info["name"], info["cpath"])
    shorts = info["name"].replace("PetSX甄选 ", "").split(" ")[0]
    cnt = random.randint(5, 10)
    used = set()
    for n in range(cnt):
        f1 = random.choice(st["fresh"]); t1 = random.choice(st["taste"]); sc = random.choice(st["scene"])
        forms = [
            f"{shorts}{f1}，{t1}，{random.choice(GENS)}。",
            f"{f1}，{sc}，{t1}，{random.choice(GENS)}。",
            f"{shorts}{f1}！{random.choice(GENS)}，{sc}。",
            f"{t1}，{f1}。{sc}，满意的一次购物。",
            f"{random.choice(GENS)}。{shorts}{t1}，{sc}，值得一试。",
        ]
        content = random.choice(forms)
        guard = 0
        while content in used and guard < 10:
            f1 = random.choice(st["fresh"]); t1 = random.choice(st["taste"]); sc = random.choice(st["scene"])
            content = random.choice(forms)
            guard += 1
        used.add(content)
        days = random.randint(1, 25)
        cn = random.choice(NAMES)
        sku = random.choice(info["skus"])
        gname_esc = info["name"].replace("'", "''")
        content_esc = content.replace("'", "''")
        sql.append(
            f"INSERT INTO li_member_evaluation (id, create_by, create_time, delete_flag, content, goods_id, goods_image, goods_name, grade, "
            f"have_image, member_name, order_no, reply, status, delivery_score, description_score, service_score, store_id, store_name, sku_id) "
            f"VALUES ({EID}, 'admin', NOW(6) - INTERVAL {days} DAY, b'0', '{content_esc}', '{gid}', '{info['thumb']}', '{gname_esc}', 5, 0, "
            f"'{cn}', CONCAT('RV', {EID % 100000000}), '{random.choice(REPLY)}', 'OPEN', 5, 5, 5, '{info['sid']}', '{info['sname']}', NULL);"
        )
        EID += 1
    sql.append(f"UPDATE li_goods SET comment_num={cnt} WHERE id='{gid}';")

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\apply_reviews_v2.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")
print(f"SQL 完成：{len(sql)} 条（{len(goods)} 商品 × 随机 5-10 条好评）")
