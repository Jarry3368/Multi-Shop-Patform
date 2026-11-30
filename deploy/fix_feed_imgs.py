# -*- coding: utf-8 -*-
"""首页猜你喜欢的 15 张缩略图换成真实爬取图"""
import json, subprocess

raw = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
    '/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N -e '
    '"SELECT page_data FROM li_page_data WHERE id=2115743299818201089;" 2>/dev/null'],
    capture_output=True).stdout.decode('utf-8', 'ignore').strip()
d = json.loads(raw)
CDN = 'https://api.petsx.uk/files/goods'

def walk(n):
    if isinstance(n, dict):
        if n.get('type') == 'recommendFeed':
            goods = (n.get('options') or {}).get('goods') or []
            for idx, g in enumerate(goods, 1):
                gi = (idx * 2) % 36 or 36
                g['thumbnail'] = f'{CDN}/r{gi:02d}_1.jpg'
        for v in n.values():
            walk(v)
    elif isinstance(n, list):
        for v in n:
            walk(v)

walk(d)
esc = json.dumps(d, ensure_ascii=False).replace('\\', '\\\\').replace("'", "''")
open(r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\page_fix_feed.sql', 'w', encoding='utf-8').write(
    f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;\n")
print('page_fix_feed.sql OK')
