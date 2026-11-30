# -*- coding: utf-8 -*-
"""首页轮播 Banner 生成：3 张餐饮主题（1920x480），PetSX 风格"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

OUT = r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\branding\banners"
os.makedirs(OUT, exist_ok=True)
F_TITLE = "C:/Windows/Fonts/msyhbd.ttc"
F_SUB = "C:/Windows/Fonts/msyh.ttc"
W, H = 1920, 480

def paw(d, cx, cy, s, color):
    # 简易爪印：掌垫+3趾
    d.ellipse([cx-s*0.42, cy, cx+s*0.42, cy+s*0.62], fill=color)
    for dx, dy in [(-0.34, -0.18), (0, -0.30), (0.34, -0.18)]:
        d.ellipse([cx+dx*s-s*0.13, cy+dy*s-s*0.17, cx+dx*s+s*0.13, cy+dy*s+s*0.17], fill=color)

def make(idx, grad, title, sub, tag, paw_color, accent):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    # 垂直渐变背景
    for y in range(H):
        t = y / H
        c = tuple(int(grad[0][k]*(1-t) + grad[1][k]*t) for k in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # 大半透明圆装饰
    for cx, cy, r, alpha in [(1750, 80, 260, 26), (150, 430, 300, 20), (1250, 500, 200, 16)]:
        ov = Image.new("RGBA", (W, H), (0,0,0,0))
        od = ImageDraw.Draw(ov)
        od.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255,255,255,alpha))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(img)
    # 爪印装饰（右侧一串，渐隐）
    for i, (px, py, ps) in enumerate([(1450, 130, 90), (1590, 240, 70), (1500, 370, 55), (1720, 160, 46), (1700, 330, 40)]):
        fade = tuple(int(paw_color[k] * (1 - i*0.12)) for k in range(3))
        paw(d, px, py, ps, fade + (255,))
    # 左侧文案
    f_tag = ImageFont.truetype(F_SUB, 26)
    f_title = ImageFont.truetype(F_TITLE, 84)
    f_sub = ImageFont.truetype(F_SUB, 34)
    # 顶部小标签
    tw = d.textlength(tag, font=f_tag)
    d.rounded_rectangle([110, 86, 110+tw+48, 140], radius=27, fill=accent)
    d.text((110+24, 96), tag, font=f_tag, fill=(255,255,255))
    # 主标题
    d.text((104, 176), title, font=f_title, fill=(30, 40, 55))
    # 副标题
    d.text((110, 300), sub, font=f_sub, fill=(70, 80, 95))
    # 底部小字
    d.text((110, 372), "PetSX 甄选 · 产地直采 · 坏损包退", font=ImageFont.truetype(F_SUB, 24), fill=(120, 130, 145))
    path = f"{OUT}/banner{idx}.png"
    img.save(path)
    print("saved", path)

# 1 生鲜果蔬：翠绿
make(1, ((222, 245, 224), (152, 210, 165)), "产地直采 · 新鲜到家", "时令蔬菜水果 每日现摘现发 冷链速达", "生鲜果蔬", (56, 118, 74), (46, 160, 90))
# 2 肉禽海鲜：暖橙红
make(2, ((255, 236, 224), (244, 170, 140)), "肉禽蛋品 · 海鲜直达", "谷饲牛排 深海捕捞 当日屠冷链鲜配", "肉禽水产", (170, 70, 30), (230, 100, 40))
# 3 火锅预制：紫红暖调
make(3, ((250, 232, 240), (236, 170, 200)), "火锅烧烤 · 一站购齐", "肥牛丸子 预制菜肴 十分钟上桌", "火锅食材", (150, 40, 90), (215, 60, 130))
print("DONE")
