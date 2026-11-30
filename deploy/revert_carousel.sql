-- 恢复原版轮播图（官方演示图 + 原标题原链接）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"img": "https://api.petsx.uk/files/carousel/banner1.png", "title": "产地直采 · 新鲜到家", "url": "/coupon"}',
  '{"img": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_1.png", "title": "出游囤好货 · 迎接小长假", "url": "/coupon"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"img": "https://api.petsx.uk/files/carousel/banner2.png", "title": "肉禽蛋品 · 海鲜直达", "url": "/goodsList?categoryId=9100000000000000002"}',
  '{"img": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_2.png", "title": "爆款潮电 · 科技新品首发", "url": "/goodsList?categoryId=1348576427268399553"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"img": "https://api.petsx.uk/files/carousel/banner3.png", "title": "火锅烧烤 · 一站购齐", "url": "/goodsList?categoryId=9100000000000000006"}',
  '{"img": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_3.png", "title": "原产地直采 · 绿色鲜果集市", "url": "/goodsList?categoryId=1348576427268399363"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"img": "https://api.petsx.uk/files/carousel/banner1.png", "title": "甄选好物 · 品质生鲜", "url": "/goodsList?categoryId=9100000000000000001"}',
  '{"img": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_4.png", "title": "甄选大牌美妆 · 唤醒肌肤活力", "url": "/goodsList?categoryId=1348576427268399318"}');

SELECT id,
  page_data LIKE '%files/carousel/banner%' AS mine_left,
  page_data LIKE '%lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_1.png%' AS original_back
FROM li_page_data WHERE page_type='INDEX';
