-- 10 显示器 → 苹果
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "10", "goodsName": "15.6英寸 4K超高清便携式显示器 Type-C一线直连高色域", "price": "1299.00", "originalPrice": "1699.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_3.png"}',
  '{"id": "7800000000000000037", "goodsId": "9200000000000000005", "goodsName": "PetSX甄选 精选苹果 3kg 标准装", "price": "15.90", "originalPrice": "19.90", "thumbnail": "https://api.petsx.uk/files/goods/r41_1.jpg"}')
WHERE id=2115743299818201089;

-- 11 台灯 → 猕猴桃
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "11", "goodsName": "国AA级减蓝光润眼长臂台灯 智能感光多档色温无极调光", "price": "249.00", "originalPrice": "359.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_4.png"}',
  '{"id": "7800000000000000038", "goodsId": "9200000000000000007", "goodsName": "PetSX甄选 红心猕猴桃 12 粒装", "price": "16.90", "originalPrice": "20.90", "thumbnail": "https://api.petsx.uk/files/goods/r43_1.jpg"}')
WHERE id=2115743299818201089;

-- 12 拉杆箱 → 芒果
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '{"id": "12", "goodsName": "航空级铝镁合金静音万向轮拉杆登机箱 20英寸防刮耐磨", "price": "499.00", "originalPrice": "699.00", "thumbnail": "https://lilishop-pc.oss-cn-beijing.aliyuncs.com/static/goods/goods_7.png"}',
  '{"id": "7800000000000000039", "goodsId": "9200000000000000008", "goodsName": "PetSX甄选 大芒果 2kg 家庭装", "price": "18.80", "originalPrice": "23.50", "thumbnail": "https://api.petsx.uk/files/goods/r44_1.jpg"}')
WHERE id=2115743299818201089;

-- 楼层分类指向旧分类（已删） → 改为在售新分类（时令蔬菜）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"categoryId": "1348576427268399555"',
  '"categoryId": "9100000000000000101"')
WHERE id=2115743299818201089;

-- 楼层 categoryName 脏数据清理
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"平板电视\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t\\t"',
  '"时令蔬菜"')
WHERE id=2115743299818201089;

SELECT
  page_data LIKE '%显示器%' AS demo_monitor,
  page_data LIKE '%台灯%' AS demo_lamp,
  page_data LIKE '%拉杆%' AS demo_case,
  page_data LIKE '%1348576427268399555%' AS old_cat
FROM li_page_data WHERE id=2115743299818201089;
