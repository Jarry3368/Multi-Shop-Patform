UPDATE li_page_data SET page_data = REPLACE(page_data,
  '"hotWords": ["手机", "数码家电", "秋季上新", "电脑整机", "智能手表"]',
  '"hotWords": ["赣南脐橙", "三文鱼", "谷饲牛排", "火锅底料", "五常大米", "肥牛卷"]')
WHERE id=2115743299818201089;
SELECT ROW_COUNT() AS updated;
