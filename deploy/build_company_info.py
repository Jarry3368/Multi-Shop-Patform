# -*- coding: utf-8 -*-
"""公司信息完善 v2：底部备案/公司名 + 关于我们 + 证照信息 文章内容"""
import json, subprocess

random_dummy = None
CDN = "https://api.petsx.uk/files/article"
COMPANY = "北京中恒晟秦餐饮管理有限公司"
ICP = "京ICP备2025156779号"

def sh(cmd):
    return subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'ignore').strip()

# ---------- 1. BASE_SETTING ----------
base_setting = json.loads(sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
    "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N -e "
    "\"SELECT setting_value FROM li_setting WHERE id='BASE_SETTING';\" 2>/dev/null"]))
base_setting["icp"] = ICP
base_setting["companyName"] = COMPANY
base_setting["copyrightOwner"] = COMPANY
bs_esc = json.dumps(base_setting, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
sql = [f"UPDATE li_setting SET setting_value='{bs_esc}' WHERE id='BASE_SETTING';"]

# ---------- 2. 装修 footer icp/公司名 ----------
open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q2.sql", "w", encoding="utf-8").write(
    "SELECT page_data FROM li_page_data WHERE id=2115743299818201089;\n")
sh(['scp', '-q', r'E:\BUILD_SOFT_PROJECT\plilishop\deploy\_q2.sql', 'ubuntu@43.129.229.166:/tmp/q2.sql'])
raw_page = sh(['ssh', '-o', 'BatchMode=yes', '-p', '22', 'ubuntu@43.129.229.166',
    "/www/server/mysql/bin/mysql -h127.0.0.1 -ulilishop -pNftwiSf7dnmpxknM lilishop --default-character-set=utf8mb4 -N < /tmp/q2.sql"]).strip()
page = json.loads(raw_page)

def global_replace(node):
    if isinstance(node, dict):
        for k, v in list(node.items()):
            if isinstance(v, str) and ("2000969" in v or "宏业汇成" in v):
                node[k] = v.replace("京ICP备20009696号-1", ICP).replace("北京宏业汇成科技有限公司", COMPANY)
            global_replace(v)
    elif isinstance(node, list):
        for v in node:
            global_replace(v)
global_replace(page)

esc = json.dumps(page, ensure_ascii=False).replace("\\", "\\\\").replace("'", "''")
sql.append(f"UPDATE li_page_data SET page_data='{esc}' WHERE id=2115743299818201089;")

# ---------- 3. 证照信息 / 关于我们 文章 ----------
LICENSE = CDN + "/license.png"
TELECOM = CDN + "/telecom.png"

def img_tag(src):
    return '<p style="text-align:center;margin:18px 0;"><img src="' + src + '" style="max-width:640px;width:100%;border:1px solid #eee;border-radius:6px;box-shadow:0 2px 10px rgba(0,0,0,.08);"/></p>'

def td(label, value):
    return '<tr><td style="border:1px solid #e5e5e5;padding:8px 14px;background:#fafafa;width:150px;">' + label + '</td><td style="border:1px solid #e5e5e5;padding:8px 14px;">' + value + '</td></tr>'

cert_rows = "".join([
    td("公司名称", COMPANY),
    td("统一社会信用代码", "91110106MAK1P6Y2X9"),
    td("企业类型", "有限责任公司（自然人独资）"),
    td("法定代表人", "张春利"),
    td("注册资本", "500 万元人民币"),
    td("成立日期", "2025 年 11 月 25 日"),
    td("营业期限", "2025 年 11 月 25 日至长期"),
    td("住所", "北京市丰台区马家堡路 180 号 3 层 335-1908"),
    td("登记机关", "北京市丰台区市场监督管理局"),
])
cert_rows2 = "".join([
    td("经营许可证编号", "京B2-20260319"),
    td("公司名称", COMPANY),
    td("法定代表人", "张春利"),
    td("业务种类", "互联网信息服务（详见附页）"),
    td("发证机关", "北京市通信管理局"),
    td("发证日期", "2026 年 08 月 18 日"),
    td("有效期至", "2031 年 01 月 28 日"),
])
cert_parts = [
    '<div style="max-width:860px;margin:0 auto;font-size:15px;color:#333;">',
    '<h2 style="text-align:center;">证照信息</h2>',
    '<p style="text-align:center;color:#999;">依照《网络交易监督管理办法》要求，公示平台经营者相关证照信息</p>',
    '<h3>一、营业执照</h3>',
    '<table style="border-collapse:collapse;width:100%;font-size:14px;">' + cert_rows + '</table>',
    img_tag(LICENSE),
    '<h3>二、增值电信业务经营许可证（ICP）</h3>',
    '<table style="border-collapse:collapse;width:100%;font-size:14px;">' + cert_rows2 + '</table>',
    img_tag(TELECOM),
    '<p style="color:#999;font-size:13px;">注：以上证照信息经由公司授权公示，如需核验可通过国家企业信用信息公示系统（www.gsxt.gov.cn）查询。</p>',
    '</div>',
]
cert_html = "".join(cert_parts).replace("'", "''")
sql.append("UPDATE li_article SET content='" + cert_html + "', update_time=NOW(6) WHERE id=1371992635077558272;")

about_rows = "".join([
    '<li>公司名称：' + COMPANY + '</li>',
    '<li>公司地址：北京市丰台区马家堡路 180 号 3 层 335-1908</li>',
    '<li>ICP 备案号：' + ICP + '</li>',
    '<li>增值电信业务经营许可证：京B2-20260319</li>',
])
about_parts = [
    '<div style="max-width:860px;margin:0 auto;font-size:15px;color:#333;line-height:1.9;">',
    '<h2 style="text-align:center;">关于我们</h2>',
    '<p style="text-indent:2em;">' + COMPANY + '成立于 2025 年，注册资本 500 万元人民币，是一家专注于餐饮供应链与品质食材电商服务的企业。公司依托严格的供应商准入体系与完善的冷链物流网络，为广大家庭用户与企业客户提供新鲜、安全、高性价比的生鲜食材、粮油调味、预制菜肴等产品。</p>',
    '<p style="text-indent:2em;">平台秉承"产地直采、层层质检、坏损包退"的服务理念，从源头把控品质，让每一份食材都可溯源、更放心。我们的团队始终以用户体验为中心，持续优化选品、配送与售后服务，致力于成为值得信赖的餐饮食材一站式采购平台。</p>',
    '<h3>联系我们</h3>',
    '<ul style="list-style:none;padding-left:1em;">' + about_rows + '</ul>',
    '<h3>企业资质</h3>',
    img_tag(LICENSE),
    img_tag(TELECOM),
    '</div>',
]
about_html = "".join(about_parts).replace("'", "''")
sql.append("UPDATE li_article SET content='" + about_html + "', update_time=NOW(6) WHERE id=1427235479678693377;")

open(r"E:\BUILD_SOFT_PROJECT\plilishop\deploy\apply_company.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")
print(f"SQL 完成：{len(sql)} 条（BASE_SETTING + 装修footer + 证照信息 + 关于我们）")
