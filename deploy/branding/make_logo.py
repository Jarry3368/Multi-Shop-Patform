# -*- coding: utf-8 -*-
"""PetSX 品牌图生成：爪印图形 + PetSX 字标（透明底横版/白字版/方形图标/ico）"""
from PIL import Image, ImageDraw, ImageFont

OUT = r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\branding"
FONT_BOLD = "C:/Windows/Fonts/ariblk.ttf"       # Arial Black
FONT_SUB  = "C:/Windows/Fonts/arialbd.ttf"      # Arial Bold

ORANGE_TOP = (255, 154, 44)    # #FF9A2C
ORANGE_BOT = (255, 106, 0)     # #FF6A00
INK        = (43, 52, 69)      # #2B3445 深蓝灰

def gradient(size, top, bottom):
    w, h = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    return img

def paw_mask(size):
    """爪印形状 alpha 遮罩：掌垫 + 4 趾垫"""
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    w, h = size
    s = min(w, h)
    # 掌垫（心形圆掌）
    pad_w, pad_h = int(s * 0.52), int(s * 0.46)
    cx, cy = int(w * 0.5), int(h * 0.66)
    d.ellipse([cx - pad_w // 2, cy - pad_h // 2, cx + pad_w // 2, cy + pad_h // 2], fill=255)
    # 四个趾垫（左->右，中间两个略高）
    toe_w, toe_h = int(s * 0.17), int(s * 0.24)
    toes = [(0.22, 0.40), (0.40, 0.30), (0.60, 0.30), (0.78, 0.40)]
    for fx, fy in toes:
        tx, ty = int(w * fx), int(h * fy)
        d.ellipse([tx - toe_w // 2, ty - toe_h // 2, tx + toe_w // 2, ty + toe_h // 2], fill=255)
    return m

def paw_colored(size):
    grad = gradient(size, ORANGE_TOP, ORANGE_BOT)
    paw = Image.new("RGBA", size, (0, 0, 0, 0))
    paw.paste(grad, (0, 0), paw_mask(size))
    return paw

# ---------- 1) 方形图标 256×256（favicon / App 图标） ----------
icon = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
paw = paw_colored((180, 180))
icon.alpha_composite(paw, ((256 - 180) // 2, (256 - 180) // 2))
icon.save(f"{OUT}/icon.png")
icon.save(f"{OUT}/icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

# ---------- 2) 横版主 logo 420×110（爪印 + PetSX + 副标） ----------
def make_logo(text_color, sub_color, path):
    W, H = 460, 112
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paw = paw_colored((92, 92))
    img.alpha_composite(paw, (4, (H - 92) // 2))
    f_main = ImageFont.truetype(FONT_BOLD, 56)
    f_sub = ImageFont.truetype(FONT_SUB, 17)
    d = ImageDraw.Draw(img)
    x = 108
    d.text((x, 8), "PetSX", font=f_main, fill=text_color)
    d.text((x + 2, 72), "PETSX.UK", font=f_sub, fill=sub_color)
    # 保存时裁掉右侧空白
    bbox = img.getbbox()
    img.crop(bbox).save(path)

make_logo(INK, (255, 106, 0), f"{OUT}/logo.png")            # 深字版（浅色背景用）
make_logo((255, 255, 255, 255), (255, 200, 140, 255), f"{OUT}/logo-white.png")  # 反白版（深色背景用）

print("生成完成：icon.png / icon.ico / logo.png / logo-white.png")
