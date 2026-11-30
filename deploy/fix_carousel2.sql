UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"img": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/carousel/banner_4.png", "title": "甄选大牌美妆 · 唤醒肌肤活力", "url": "/goodsList?categoryId=1348576427268399318"}',
  '{"img": "https://api.petsx.uk/files/carousel/banner1.png", "title": "甄选好物 · 品质生鲜", "url": "/goodsList?categoryId=9100000000000000001"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '/goodsList?categoryId=1348576427268399363',
  '/goodsList?categoryId=9100000000000000006');
SELECT id, page_data LIKE '%lilishop-pc.oss%' AS oss_left FROM li_page_data WHERE page_type='INDEX';
