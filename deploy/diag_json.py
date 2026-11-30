import json

raw = open(r'E:/BUILD_SOFT_PROJECT/plilishop/deploy/broken.json', encoding='utf-8', errors='replace').read()
d = json.loads(raw)
pd = d['result']['pageData']
print('pageData 长度:', len(pd))
try:
    inner = json.loads(pd)
    print('内层解析成功')
    names = []
    def walk(n):
        if isinstance(n, dict):
            o = n.get('options') or {}
            g = o.get('goods')
            if isinstance(g, list) and g:
                names.append((n.get('type'), len(g), str(g[0].get('goodsName'))[:20]))
            for v in n.values(): walk(v)
        elif isinstance(n, list):
            for v in n: walk(v)
    walk(inner)
    for a in names: print(a)
except json.JSONDecodeError as e:
    print('内层解析失败 at', e.pos, ':', e.msg)
    print('前80:', repr(pd[max(0, e.pos-80):e.pos]))
    print('后80:', repr(pd[e.pos:e.pos+80]))
