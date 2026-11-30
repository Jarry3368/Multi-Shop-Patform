-- 演示商品全局替换（名+图+价，保留 JSON 结构）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "1", "goodsName": "旗舰 5G 智能手机 12GB+256GB 超光影影像系统", "price": "3999.00", "originalPrice": "4599.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_1.png"}',
  '{"id": "1", "goodsName": "PetSX甄选 赣南脐橙 净重5斤 大果70mm", "price": "29.90", "originalPrice": "36.90", "thumbnail": "https://api.petsx.uk/files/goods/r04_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "2", "goodsName": "无线头戴式深度主动降噪蓝牙耳机 空间音频Hi-Res", "price": "1099.00", "originalPrice": "1499.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_2.png"}',
  '{"id": "2", "goodsName": "PetSX甄选 三文鱼刺身段 250g 冰鲜装", "price": "49.90", "originalPrice": "62.90", "thumbnail": "https://api.petsx.uk/files/goods/r13_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "3", "goodsName": "14英寸 全面屏轻薄商务笔记本电脑 酷睿i7 高刷防眩光", "price": "5699.00", "originalPrice": "6299.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_3.png"}',
  '{"id": "3", "goodsName": "PetSX甄选 五常长粒香米 5kg 标准袋", "price": "59.90", "originalPrice": "74.90", "thumbnail": "https://api.petsx.uk/files/goods/r19_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "4", "goodsName": "运动健康专业监测智能手表 心率血氧长续航50米防水", "price": "899.00", "originalPrice": "1199.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_4.png"}',
  '{"id": "4", "goodsName": "PetSX甄选 谷饲原切牛排 500g 家庭装", "price": "89.90", "originalPrice": "112.90", "thumbnail": "https://api.petsx.uk/files/goods/r08_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "5", "goodsName": "奢宠酵母焕活修护精华露 50ml 紧致淡纹抗皱滋养", "price": "680.00", "originalPrice": "890.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_5.png"}',
  '{"id": "5", "goodsName": "PetSX甄选 厄瓜多尔白虾 1kg 冷冻装", "price": "59.90", "originalPrice": "74.90", "thumbnail": "https://api.petsx.uk/files/goods/r16_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "6", "goodsName": "意式半自动家用复古咖啡机 20Bar高压恒温萃取蒸汽奶泡", "price": "899.00", "originalPrice": "1280.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_6.png"}',
  '{"id": "6", "goodsName": "PetSX甄选 老坛酸菜鱼 450g 加热即食", "price": "25.80", "originalPrice": "32.90", "thumbnail": "https://api.petsx.uk/files/goods/r31_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "7", "goodsName": "碳板专业竞速轻量缓震跑步鞋 透气防滑男女同款潮鞋", "price": "459.00", "originalPrice": "699.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_7.png"}',
  '{"id": "7", "goodsName": "PetSX甄选 每日坚果混合装 750g 礼盒装", "price": "59.00", "originalPrice": "73.90", "thumbnail": "https://api.petsx.uk/files/goods/r25_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "8", "goodsName": "极简静音无雾负离子香薰加湿器 大容量客厅卧室通用", "price": "299.00", "originalPrice": "399.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_8.png"}',
  '{"id": "8", "goodsName": "PetSX甄选 火锅丸子拼盘 1kg 混装", "price": "29.90", "originalPrice": "37.90", "thumbnail": "https://api.petsx.uk/files/goods/r35_1.jpg"}');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "9", "goodsName": "智能降噪AI翻译蓝牙墨镜 超轻防紫外线偏光太阳镜", "price": "599.00", "originalPrice": "799.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_1.png"}',
  '{"id": "9", "goodsName": "PetSX甄选 红颜草莓 500g 精品盒装", "price": "39.90", "originalPrice": "49.90", "thumbnail": "https://api.petsx.uk/files/goods/r06_1.jpg"}');

-- 热词残留（第二个数组格式）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"hotWords":["手机","数码家电","秋季上新","电脑整机","智能手表"]',
  '"hotWords":["赣南脐橙","三文鱼","谷饲牛排","火锅底料","五常大米","肥牛卷"]');
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"hotWords": ["手机", "智能手表"]',
  '"hotWords": ["赣南脐橙", "三文鱼"]');

SELECT
  page_data LIKE '%旗舰 5G%' AS demo1,
  page_data LIKE '%智能手表%' AS demo2,
  page_data LIKE '%手机%' AS demo3,
  page_data LIKE '%赣南脐橙%' AS new_ok
FROM li_page_data WHERE id=2115743299818201089;
