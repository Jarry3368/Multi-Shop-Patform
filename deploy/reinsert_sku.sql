-- 物理重建 36 个 SKU（从 li_goods 数据派生，specs 合法 JSON 对象）
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE slot5 AS SELECT id, ROW_NUMBER() OVER (ORDER BY id) rn FROM li_goods WHERE delete_flag=b'0';

INSERT INTO li_goods_sku
  (id, create_by, create_time, delete_flag, update_by, update_time, big, brand_id, buy_count, category_path, comment_num, cost,
   goods_id, goods_name, goods_unit, grade, intro, auth_flag, market_enable, original, price, quantity, recommend,
   sales_model, self_operated, store_id, store_name, selling_point, small, sn, template_id, thumbnail, weight, goods_type, alert_quantity, specs)
SELECT
  7700000000000000000 + s5.rn, 'admin', NOW(6), b'0', 'admin', NOW(6),
  g.big, 0, g.buy_count, g.category_path, 10, g.cost,
  g.id, g.goods_name, IFNULL(g.goods_unit,'件'), 5, g.intro, g.auth_flag, g.market_enable, g.original, g.price, g.quantity, g.recommend,
  'RETAIL', b'1', g.store_id, g.store_name, g.selling_point, g.small, CONCAT('PETSXSKU', s5.rn), g.template_id, g.thumbnail, g.weight, 'GOODS', 100, '{}'
FROM li_goods g JOIN slot5 s5 ON g.id = s5.id;

DELETE FROM li_goods_sku WHERE goods_id IN (SELECT id FROM slot5) OR id NOT BETWEEN 7700000000000000001 AND 7700000000000000099;
