SELECT
    order_item_id,
    order_id,
    r_id                                AS restaurant_id,
    NULLIF(UPPER(TRIM(f_id)), '')       AS food_id,
    price                               AS unit_price,
    quantity,
    line_amount
FROM {{ source('raw', 'order_items') }}
WHERE order_item_id IS NOT NULL
  AND order_id IS NOT NULL
  AND COALESCE(quantity, 0) > 0
  AND COALESCE(unit_price, 0) >= 0
  AND COALESCE(line_amount, 0) >= 0
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_item_id
    ORDER BY line_amount DESC NULLS LAST
) = 1