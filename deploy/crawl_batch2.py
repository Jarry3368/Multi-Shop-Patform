# -*- coding: utf-8 -*-
"""第二批：48 个新餐饮商品关键词，每词 8 张图（4 主图 + 4 详情备图）"""
import re, time, json, os
import urllib.request, ssl

OUT = r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\goods_real2"
os.makedirs(OUT, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

KEYWORDS = [
    # 时令蔬菜
    "西红柿", "土豆", "西兰花", "胡萝卜",
    # 新鲜水果
    "苹果", "水蜜桃", "猕猴桃", "芒果",
    # 猪牛羊肉
    "牛腩", "猪排骨", "羊肉", "猪蹄",
    # 禽蛋豆制
    "鸭蛋", "鸡翅", "鸡爪", "香干",
    # 鱼类
    "黄花鱼", "鳕鱼", "鲫鱼", "龙利鱼",
    # 虾蟹贝类
    "基围虾", "大闸蟹", "生蚝", "鱿鱼",
    # 米面粮油
    "挂面", "糯米", "玉米油", "荞麦面",
    # 调味酱料
    "蚝油", "豆瓣酱", "番茄酱", "花椒",
    # 休闲零食
    "薯片", "饼干", "开心果", "牛肉干",
    # 酒水饮料
    "可乐", "红茶", "白酒", "椰汁",
    # 预制菜肴
    "鱼香肉丝", "狮子头", "糖醋里脊", "小炒黄牛肉",
    # 火锅烧烤
    "羊肉串", "鸭血", "豆腐皮", "烤鱼",
]

IMG_RE = re.compile(r'//imgservice\d+\.suning\.cn/uimg1/b2c/image/([A-Za-z0-9_-]+\.(?:jpg|png))')

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    return urllib.request.urlopen(req, timeout=timeout, context=ctx).read()

manifest = {}
fail = []
for i, kw in enumerate(KEYWORDS, 1):
    idx = 36 + i  # 续接第一批编号：r37 起
    url = "https://search.suning.com/" + urllib.request.quote(kw) + "/"
    try:
        html = fetch(url).decode("utf-8", "ignore")
        seen, hashes = set(), []
        for h in IMG_RE.findall(html):
            if h not in seen:
                seen.add(h); hashes.append(h)
            if len(hashes) >= 8:
                break
        if not hashes:
            fail.append(kw); print(f"[{idx}] {kw}: no imgs"); continue
        got = []
        for n, h in enumerate(hashes, 1):
            img_url = f"https://imgservice1.suning.cn/uimg1/b2c/image/{h}_800w_800h_4e"
            try:
                data = fetch(img_url)
                if len(data) < 8000:
                    raise ValueError("small")
                path = f"{OUT}/r{idx:02d}_{n}.jpg"
                open(path, "wb").write(data)
                got.append({"file": f"r{idx:02d}_{n}.jpg"})
            except Exception:
                try:
                    data = fetch(f"https://imgservice1.suning.cn/uimg1/b2c/image/{h}_400w_400h_4e")
                    path = f"{OUT}/r{idx:02d}_{n}.jpg"
                    open(path, "wb").write(data)
                    got.append({"file": f"r{idx:02d}_{n}.jpg"})
                except Exception:
                    pass
        manifest[str(idx)] = {"kw": kw, "imgs": got}
        print(f"[{idx}] {kw}: {len(got)} imgs", flush=True)
        time.sleep(2.5)
    except Exception as e:
        fail.append(kw); print(f"[{idx}] {kw}: page fail {e}", flush=True)

json.dump(manifest, open(f"{OUT}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
total = sum(len(v["imgs"]) for v in manifest.values())
print(f"DONE {len(manifest)}/48 words, {total} imgs; fail: {fail}")
