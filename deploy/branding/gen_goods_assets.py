# -*- coding: utf-8 -*-
"""餐饮商城商品图/分类图批量生成（统一风格：品类渐变底 + 品名 + 规格 + PetSX 角标）"""
from PIL import Image, ImageDraw, ImageFont
import os, json

OUT = r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\branding\goods_assets"
os.makedirs(OUT, exist_ok=True)

F_TITLE = "C:/Windows/Fonts/msyhbd.ttc"    # 微软雅黑粗
F_SUB   = "C:/Windows/Fonts/msyh.ttc"      # 微软雅黑

# 一级分类色系（顶色, 底色, 深字色）
THEMES = {
    "sxsg": ((215, 245, 220), (160, 214, 173), (33, 76, 47)),   # 生鲜果蔬 绿
    "rqdp": ((255, 234, 229), (240, 171, 153), (110, 42, 30)),  # 肉禽蛋品 红
    "schx": ((226, 243, 255), (157, 205, 240), (22, 66, 110)),  # 水产海鲜 蓝
    "lytw": ((255, 246, 214), (245, 213, 130), (110, 80, 12)),  # 粮油调味 黄
    "lsjy": ((255, 236, 214), (250, 180, 120), (120, 60, 15)),  # 零食酒饮 橙
    "yzsc": ((240, 231, 255), (190, 165, 240), (68, 40, 130)),  # 预制食材 紫
}

# (商品名, 规格, 一级key, 价格) —— 12 末级 × 3 = 36
GOODS = [
    ("云南小黄姜", "500g 装", "sxsg", 9.9), ("水果黄瓜", "1kg 装", "sxsg", 8.8), ("有机菠菜", "300g 盒装", "sxsg", 6.5),
    ("赣南脐橙", "5 斤装", "sxsg", 29.9), ("海南香蕉", "2kg 把装", "sxsg", 19.9), ("红颜草莓", "300g 盒装", "sxsg", 25.8),
    ("黑猪五花肉", "500g 冷鲜", "rqdp", 32.8), ("谷饲原切牛排", "200g 片装", "rqdp", 39.9), ("羔羊肉卷", "500g 卷装", "rqdp", 45.0),
    ("散养土鸡蛋", "30 枚箱装", "rqdp", 26.8), ("三黄鸡整只", "约1kg 冷鲜", "rqdp", 29.9), ("卤水老豆腐", "400g 盒装", "rqdp", 4.5),
    ("三文鱼刺身段", "250g 冰鲜", "schx", 49.9), ("鲜活鲈鱼", "约500g 条", "schx", 22.8), ("带鱼中段", "500g 冷冻", "schx", 19.9),
    ("厄瓜多尔白虾", "1kg 冷冻", "schx", 59.9), ("鲜活梭子蟹", "500g 组", "schx", 39.9), ("蒜蓉粉丝扇贝", "6 只装", "schx", 18.8),
    ("五常长粒香米", "5kg 袋装", "lytw", 59.9), ("纯香调和油", "5L 桶装", "lytw", 69.9), ("雪花小麦粉", "2.5kg 袋装", "lytw", 19.9),
    ("零添加酿造酱油", "500ml 瓶装", "lytw", 8.9), ("小磨芝麻香油", "250ml 瓶装", "lytw", 15.8), ("牛油火锅底料", "450g 块装", "lytw", 16.9),
    ("每日坚果混合装", "750g 礼盒", "lsjy", 59.0), ("蜜汁猪肉脯", "200g 袋装", "lsjy", 22.8), ("零食大礼包", "整箱 30 包", "lsjy", 29.9),
    ("精酿原浆啤酒", "500ml×6 罐", "lsjy", 39.9), ("饮用天然水", "550ml×24 瓶", "lsjy", 26.9), ("100% 果汁饮料", "1L×4 盒", "lsjy", 25.8),
    ("老坛酸菜鱼", "450g 加热即食", "yzsc", 25.8), ("梅菜扣肉", "400g 加热即食", "yzsc", 22.9), ("宫保鸡丁", "350g 加热即食", "yzsc", 16.9),
    ("原切肥牛卷", "500g 涮煮", "yzsc", 35.8), ("火锅丸子拼盘", "1kg 混装", "yzsc", 29.9), ("烧烤食材全家福", "12 串组", "yzsc", 69.9),
]

CATS = [  # (key, 名称) 一级×2二级
    ("sxsg", "生鲜果蔬"), ("rqdp", "肉禽蛋品"), ("schx", "水产海鲜"),
    ("lytw", "粮油调味"), ("lsjy", "零食酒饮"), ("yzsc", "预制食材"),
]

def vgrad(size, top, bottom):
    w, h = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i]*(1-t)+bottom[i]*t) for i in range(3)))
    return img

def make_goods_img(name, spec, key, price, idx):
    W = 800
    top, bot, ink = THEMES[key]
    img = vgrad((W, W), top, bot).convert("RGBA")
    d = ImageDraw.Draw(img)
    # 装饰圆
    for cx, cy, r, alpha in [(680,120,150,26),(120,690,180,22),(700,660,110,18)]:
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255,255,255,alpha))
    # 分类小标（顶部胶囊）
    f_cat = ImageFont.truetype(F_SUB, 34)
    cat_name = dict(CATS)[key]
    tw = d.textlength(cat_name, font=f_cat)
    d.rounded_rectangle([W//2-tw//2-28, 96, W//2+tw//2+28, 168], radius=36, fill=(255,255,255,190))
    d.text((W//2-tw//2, 106), cat_name, font=f_cat, fill=ink)
    # 品名（自动缩行：每行最多 6 字）
    lines = [name[i:i+6] for i in range(0, len(name), 6)]
    fs = 88 if len(lines) == 1 else 76
    f_title = ImageFont.truetype(F_TITLE, fs)
    y = W//2 - (len(lines)*fs + 90)//2 + 20
    for ln in lines:
        tw = d.textlength(ln, font=f_title)
        d.text((W//2-tw//2, y), ln, font=f_title, fill=ink)
        y += fs + 12
    # 规格
    f_spec = ImageFont.truetype(F_SUB, 42)
    tw = d.textlength(spec, font=f_spec)
    d.text((W//2-tw//2, y+26), spec, font=f_spec, fill=ink+(230,))
    # 价格
    price_s = "¥ {:g}".format(price)
    f_price = ImageFont.truetype(F_TITLE, 54)
    d.text((54, W-150), price_s, font=f_price, fill=(255,90,40))
    # PetSX 角标
    f_b = ImageFont.truetype(F_SUB, 30)
    d.text((W-30-d.textlength("PetSX", font=f_b), W-140), "PetSX", font=f_b, fill=ink+(180,))
    path = f"{OUT}/g{idx:02d}.png"
    img.convert("RGB").save(path, quality=90)
    return path

def make_cat_img(name, key, idx):
    W = 400
    top, bot, ink = THEMES[key]
    img = vgrad((W, W), top, bot).convert("RGBA")
    d = ImageDraw.Draw(img)
    for cx, cy, r, alpha in [(340,70,90,30),(60,340,110,24)]:
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255,255,255,alpha))
    f = ImageFont.truetype(F_TITLE, 64)
    tw = d.textlength(name, font=f)
    d.text((W//2-tw//2, W//2-40), name, font=f, fill=ink)
    f2 = ImageFont.truetype(F_SUB, 30)
    tw2 = d.textlength("PetSX 餐饮商城", font=f2)
    d.text((W//2-tw2//2, W//2+60), "PetSX 餐饮商城", font=f2, fill=ink+(200,))
    path = f"{OUT}/c{idx:02d}.png"
    img.convert("RGB").save(path, quality=90)
    return path

manifest = {"goods": [], "cats": []}
for i, (n, s, k, p) in enumerate(GOODS, 1):
    manifest["goods"].append({"file": f"g{i:02d}.png", "name": n, "spec": s, "cat": k, "price": p})
for i, (k, n) in enumerate(CATS, 1):
    manifest["cats"].append({"file": f"c{i:02d}.png", "key": k, "name": n})
    make_cat_img(n, k, i)
for i, (n, s, k, p) in enumerate(GOODS, 1):
    make_goods_img(n, s, k, p, i)
json.dump(manifest, open(f"{OUT}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"生成完成：商品图 {len(GOODS)} 张 + 分类图 {len(CATS)} 张 -> {OUT}")
