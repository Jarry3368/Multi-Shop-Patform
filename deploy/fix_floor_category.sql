-- 精选商品楼层改绑生鲜果蔬一级分类（14 个在售商品，goodsCount=12 取前 12）
UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"categoryId": "9100000000000000101"',
  '"categoryId": "9100000000000000001"')
WHERE id=2115743299818201089;

UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"categoryName": "时令蔬菜"',
  '"categoryName": "生鲜果蔬"')
WHERE id=2115743299818201089;

SELECT
  page_data LIKE '%"categoryId": "9100000000000000001"%' AS bind_l1,
  page_data LIKE '%9100000000000000101%' AS still_l2
FROM li_page_data WHERE id=2115743299818201089;
