SELECT 'stg_orders' AS model_name, order_id AS record_id
FROM {{ ref('stg_orders') }}
WHERE sales_amount < 0
   OR subtotal < 0
   OR items_count <= 0
   OR sales_qty <= 0

UNION ALL

SELECT 'stg_order_items' AS model_name, order_item_id AS record_id
FROM {{ ref('stg_order_items') }}
WHERE line_amount < 0
   OR unit_price < 0
   OR quantity <= 0

UNION ALL

SELECT 'stg_reviews' AS model_name, review_id AS record_id
FROM {{ ref('stg_reviews') }}
WHERE review_rating NOT BETWEEN 1 AND 5