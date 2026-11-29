SELECT
    order_id,
    order_timestamp,
    order_date,
    user_id,
    r_id                                                                AS restaurant_id,
    NULLIF(INITCAP(TRIM(restaurant_city)), '')                          AS restaurant_city,
    NULLIF(TRIM(cuisine), '')                                           AS cuisine,
    items_count,
    sales_qty,
    subtotal,
    discount,
    delivery_fee,
    gst,
    sales_amount,
    NULLIF(UPPER(TRIM(currency)), '')                                   AS currency,
    NULLIF(TRIM(payment_method), '')                                    AS payment_method,
    NULLIF(UPPER(TRIM(order_status)), '')                               AS order_status,
    CASE
        WHEN customer_rating BETWEEN 1 AND 5 THEN customer_rating
        ELSE NULL
    END                                                                 AS customer_rating,
    CASE
        WHEN delivery_time_min > 0 AND delivery_time_min <= 300 THEN delivery_time_min
        ELSE NULL
    END                                                                 AS delivery_time_min
FROM {{ source('raw', 'orders') }}
WHERE order_id IS NOT NULL
  AND COALESCE(sales_amount, 0) >= 0
  AND COALESCE(subtotal, 0) >= 0
  AND COALESCE(discount, 0) >= 0
  AND COALESCE(delivery_fee, 0) >= 0
  AND COALESCE(gst, 0) >= 0
  AND COALESCE(items_count, 1) > 0
  AND COALESCE(sales_qty, 1) > 0
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY order_timestamp DESC NULLS LAST, sales_amount DESC NULLS LAST
) = 1