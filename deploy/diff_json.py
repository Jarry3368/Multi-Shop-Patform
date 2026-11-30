import json

origin = open(r'E:/BUILD_SOFT_PROJECT/plilishop/deploy/idx_resp.json', encoding='utf-8').read()
cf = open(r'E:/BUILD_SOFT_PROJECT/plilishop/deploy/cf_resp.json', encoding='utf-8').read()
print('源站响应长度:', len(origin), '| CF响应长度:', len(cf))
print('源站与CF字节一致:', origin == cf)

d = json.loads(origin)
pd = d['result']['pageData']
try:
    inner_origin = json.loads(pd)
    print('源站 pageData 内层解析: 成功, 长度', len(inner_origin))
except json.JSONDecodeError as e:
    inner_origin = None
    print('源站 pageData 内层解析失败 at', e.pos, ':', e.msg)
    print('失败点附近:', repr(pd[max(0, e.pos-80):e.pos+60]))

d2 = json.loads(cf)
pd2 = d2['result']['pageData']
try:
    inner_cf = json.loads(pd2)
    print('CF pageData 内层解析: 成功, 长度', len(inner_cf))
except json.JSONDecodeError as e:
    inner_cf = None
    print('CF pageData 内层解析失败 at', e.pos, ':', e.msg)
    print('失败点附近:', repr(pd2[max(0, e.pos-80):e.pos+60]))
