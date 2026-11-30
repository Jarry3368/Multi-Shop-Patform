# -*- coding: utf-8 -*-
"""从苏宁超市搜索页抓取 36 个餐饮商品的真实图片（每商品 4 张，800x800 原图，无水印）"""
import re, time, json, os
import urllib.request, ssl

OUT = r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\goods_real"
os.makedirs(OUT, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

# 与库里 36 商品一一对应的搜索词（序号 1-36）
KEYWORDS = [
    "小黄姜", "水果黄瓜", "菠菜", "脐橙", "香蕉", "草莓",
    "五花肉", "牛排", "羊肉卷", "土鸡蛋", "三黄鸡", "豆腐",
    "三文鱼", "鲈鱼", "带鱼", "白虾", "梭子蟹", "扇贝",
    "大米", "食用油", "面粉", "酱油", "芝麻香油", "火锅底料",
    "每日坚果", "猪肉脯", "零食大礼包", "精酿啤酒", "矿泉水", "果汁",
    "酸菜鱼", "梅菜扣肉", "宫保鸡丁", "肥牛卷", "火锅丸子", "烧烤食材",
]

IMG_RE = re.compile(r'//imgservice\d+\.suning\.cn/uimg1/b2c/image/([A-Za-z0-9_-]+\.(?:jpg|png))')

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    return urllib.request.urlopen(req, timeout=timeout, context=ctx).read()

manifest = {}
fail = []
for i, kw in enumerate(KEYWORDS, 1):
    url = "https://search.suning.com/" + urllib.request.quote(kw) + "/"
    try:
        html = fetch(url).decode("utf-8", "ignore")
        # 只取主列商品区（b2c/image 的资源），去重保序
        seen, hashes = set(), []
        for h in IMG_RE.findall(html):
            if h not in seen:
                seen.add(h); hashes.append(h)
            if len(hashes) >= 4:
                break
        if not hashes:
            fail.append(kw); print(f"[{i:02d}] {kw}: 未提取到图片"); continue
        got = []
        for n, h in enumerate(hashes, 1):
            big = f"https://image.suning.cn/uimg1/b2c/image/{h.split('.')[0] if False else ''}"  # placeholder
            img_url = f"https://imgservice1.suning.cn/uimg1/b2c/image/{h[:-4]}_800w_800h_4e{h[-4:]}" if False else None
            # 直接用 hash 拼 800 尺寸：hash 形如 xxxx.jpg → xxxx.jpg_800w_800h_4e
            img_url = f"https://imgservice1.suning.cn/uimg1/b2c/image/{h}_800w_800h_4e"
            try:
                data = fetch(img_url)
                if len(data) < 8000:
                    raise ValueError("too small")
                path = f"{OUT}/r{i:02d}_{n}.jpg"
                open(path, "wb").write(data)
                got.append({"file": f"r{i:02d}_{n}.jpg", "size": len(data)})
            except Exception as e:
                # 800 失败则回退 400
                try:
                    data = fetch(f"https://imgservice1.suning.cn/uimg1/b2c/image/{h}_400w_400h_4e")
                    path = f"{OUT}/r{i:02d}_{n}.jpg"
                    open(path, "wb").write(data)
                    got.append({"file": f"r{i:02d}_{n}.jpg", "size": len(data)})
                except Exception:
                    pass
        manifest[i] = {"kw": kw, "imgs": got}
        print(f"[{i:02d}] {kw}: {len(got)} 张")
        time.sleep(2.5)
    except Exception as e:
        fail.append(kw); print(f"[{i:02d}] {kw}: 页面失败 {e}")

json.dump(manifest, open(f"{OUT}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
total = sum(len(v["imgs"]) for v in manifest.values())
print(f"\n完成：{len(manifest)}/36 词成功，共 {total} 张图；失败词: {fail}")
