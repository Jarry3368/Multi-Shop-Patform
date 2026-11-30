import json

origin = open(r'E:/BUILD_SOFT_PROJECT/plilishop/deploy/idx_resp.json', encoding='utf-8').read()
cf = open(r'E:/BUILD_SOFT_PROJECT/plilishop/deploy/cf_resp.json', encoding='utf-8').read()

# 找到第一个差异字节
pos = next((i for i, (a, b) in enumerate(zip(origin, cf)) if a != b), min(len(origin), len(cf)))
print(f'第一个差异位置: {pos}')
print('源站附近:', repr(origin[pos-60:pos+80]))
print('CF附近:  ', repr(cf[pos-60:pos+80]))
print()
print('源站总长:', len(origin), '| CF总长:', len(cf), '| 差:', len(cf)-len(origin))
