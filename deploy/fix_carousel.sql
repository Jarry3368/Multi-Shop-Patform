-- 轮播图替换为餐饮主题 + 修正导航文字（两行装修数据同步）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  'https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_1.png',
  'https://api.petsx.uk/files/carousel/banner1.png');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  'https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_2.png',
  'https://api.petsx.uk/files/carousel/banner2.png');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  'https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_3.png',
  'https://api.petsx.uk/files/carousel/banner3.png');

-- 轮播文字：标题/链接换成餐饮（两行同步）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"title": "出游囤好货 · 迎接小长假"',
  '"title": "产地直采 · 新鲜到家"');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"title": "爆款潮电 · 科技新品首发"',
  '"title": "肉禽蛋品 · 海鲜直达"');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"title": "原产地直采 · 绿色鲜果集市"',
  '"title": "火锅烧烤 · 一站购齐"');

-- 快捷导航文字餐饮化（v1 行里的演示文案）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"name": "潮流数码", "href": "/goodsList?categoryId=1"}',
  '{"name": "生鲜果蔬", "href": "/goodsList?categoryId=9100000000000000001"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"name": "奢宠美妆", "href": "/goodsList?categoryId=2"}',
  '{"name": "肉禽蛋品", "href": "/goodsList?categoryId=9100000000000000002"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"name": "品质家电", "href": "/goodsList?categoryId=3"}',
  '{"name": "水产海鲜", "href": "/goodsList?categoryId=9100000000000000003"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"name": "服饰鞋包", "href": "/goodsList?categoryId=4"}',
  '{"name": "粮油调味", "href": "/goodsList?categoryId=9100000000000000004"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"name": "生鲜食品", "href": "/goodsList?categoryId=5"}',
  '{"name": "零食酒饮", "href": "/goodsList?categoryId=9100000000000000005"}');

-- 轮播旧分类跳转链接替换
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '/goodsList?categoryId=1348576427268399553',
  '/goodsList?categoryId=9100000000000000002');

SELECT
  page_data LIKE '%lilishop-pc.oss%' AS oss_left,
  page_data LIKE '%数码%' AS shuma_left,
  page_data LIKE '%banner1.png%' AS new_banner
FROM li_page_data WHERE page_type='INDEX';
