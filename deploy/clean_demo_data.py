# -*- coding: utf-8 -*-
"""清理 buyer 前端源码中所有演示数据：defaultPool + double11Preset 全部换成餐饮"""
import re, json

BASE = r"E:\BUILD_SOFT_PROJECT\plilishop\lilishop-ui\lilishop-ui-master\buyer\src"
CDN = "https://api.petsx.uk/files/goods"

# 餐饮商品池（名称, 价格, 原价, 图片）
FOODS = [
    ("PetSX甄选 云南小黄姜 500g 标准装", "9.90", "12.40", f"{CDN}/r01_1.jpg"),
    ("PetSX甄选 水果黄瓜 1kg 标准装", "8.80", "11.00", f"{CDN}/r02_1.jpg"),
    ("PetSX甄选 赣南脐橙 净重5斤 大果70mm", "29.90", "37.40", f"{CDN}/r04_1.jpg"),
    ("PetSX甄选 红颜草莓 500g 精品盒装", "25.80", "32.30", f"{CDN}/r06_1.jpg"),
    ("PetSX甄选 黑猪五花肉 1kg 家庭装", "32.80", "41.00", f"{CDN}/r07_1.jpg"),
    ("PetSX甄选 谷饲原切牛排 500g 家庭装", "39.90", "49.90", f"{CDN}/r08_1.jpg"),
    ("PetSX甄选 三文鱼刺身段 250g 冰鲜装", "49.90", "62.40", f"{CDN}/r13_1.jpg"),
    ("PetSX甄选 厄瓜多尔白虾 1kg 标准装", "59.90", "74.90", f"{CDN}/r16_1.jpg"),
    ("PetSX甄选 五常长粒香米 5kg 标准袋", "59.90", "74.90", f"{CDN}/r19_1.jpg"),
    ("PetSX甄选 牛油火锅底料 450g 标准块", "16.90", "21.10", f"{CDN}/r24_1.jpg"),
    ("PetSX甄选 每日坚果混合装 750g 礼盒装", "59.00", "73.80", f"{CDN}/r25_1.jpg"),
    ("PetSX甄选 老坛酸菜鱼 450g 标准份", "25.80", "32.30", f"{CDN}/r31_1.jpg"),
]

# ============ 1. RecommendFeed.vue defaultPool ============
f1 = f"{BASE}\\components\\indexDecorate\\components\\RecommendFeed.vue"
src = open(f1, encoding="utf-8").read()
# 找到 defaultPool 数组并替换
new_pool = "const defaultPool = [\n"
for i, (name, price, orig, img) in enumerate(FOODS[:9], 1):
    new_pool += f"  {{ id: '{i}', goodsName: '{name}', price: '{price}', originalPrice: '{orig}', thumbnail: '{img}' }},\n"
new_pool += "];"
src = re.sub(
    r"const defaultPool = \[.*?\];",
    new_pool,
    src,
    count=1,
    flags=re.DOTALL,
)
open(f1, "w", encoding="utf-8").write(src)
print("1. RecommendFeed defaultPool -> 9 个餐饮商品 ✅")

# ============ 2. double11Preset.js 演示商品 ============
f2 = f"{BASE}\\components\\indexDecorate\\presets\\double11Preset.js"
src = open(f2, encoding="utf-8").read()

# 2a. 替换 goods 数组（所有 "goodsName" 条目）
# 找到所有 goods 数组并重建
food_json_items = []
for i, (name, price, orig, img) in enumerate(FOODS, 1):
    food_json_items.append({
        "id": str(i),
        "goodsName": name,
        "price": price,
        "originalPrice": orig,
        "thumbnail": img,
    })

# 替换 JS 文件中所有 "goods": [...] 数组
def replace_goods_array(match):
    # 解析原数组长度，生成等长餐饮数组
    try:
        arr = json.loads(match.group(0)[match.group(0).index("["):match.group(0).rindex("]")+1])
        n = len(arr)
    except:
        n = 12
    items = []
    for i in range(n):
        f = FOODS[i % len(FOODS)]
        items.append(json.dumps({"id": str(i+1), "goodsName": f[0], "price": f[1], "originalPrice": f[2], "thumbnail": f[3]}, ensure_ascii=False))
    return '"goods": [' + ", ".join(items) + "]"

src = re.sub(r'"goods":\s*\[.*?\]', replace_goods_array, src, flags=re.DOTALL)

# 2b. 替换所有 lilishop-pc.oss 图片 URL
for i in range(1, 5):
    src = src.replace(
        f"https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_{i}.png",
        f"https://api.petsx.uk/files/carousel/banner{i}.png" if i <= 3 else f"https://api.petsx.uk/files/carousel/banner3.png"
    )
src = src.replace(
    "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/logo/logo.png",
    "https://api.petsx.uk/files/branding/logo.png"
)
# 其余所有 lilishop-oss/lilishop-pc 图片替换为餐饮图
src = re.sub(
    r'https://lilishop-pc\.oss-cn-beijing\.aliyuncs\.com/static/goods/goods_\d+\.png',
    lambda m: FOODS[hash(m.group(0)) % len(FOODS)][3],
    src
)
src = re.sub(
    r'https://lilishop-oss\.oss-cn-beijing\.aliyuncs\.com/[^"\s]+',
    lambda m: FOODS[hash(m.group(0)) % len(FOODS)][3],
    src
)

open(f2, "w", encoding="utf-8").write(src)
# 验证
remaining = len(re.findall(r'lilishop-pc\.oss|lilishop-oss|旗舰 5G|蓝牙耳机|笔记本|智能手表|精华露|咖啡机|跑步鞋|加湿器|太阳镜|显示器|台灯|拉杆箱|pickmall', src))
print(f"2. double11Preset.js -> 餐饮化（残留 {remaining} 处）")
if remaining > 0:
    # 列出残留
    for m in re.finditer(r'.{20}(?:lilishop-pc\.oss|lilishop-oss|旗舰 5G|pickmall).{20}', src):
        print(f"   残留: ...{m.group(0)}...")

print("\n清理完成")
