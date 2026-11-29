{{
    config(
        materialized='incremental',
        unique_key='order_item_id',
        incremental_strategy='merge',
        cluster_by=['order_date']
    )
}}

SELECT
    oi.order_item_id,
    oi.order_id,
    o.order_timestamp,
    o.order_date,
    o.user_id,
    oi.restaurant_id,
    oi.food_id,
    oi.unit_price,
    oi.quantity,
    oi.line_amount,
    COALESCE(o.order_status, 'UNKNOWN')                     AS order_status
FROM {{ ref('stg_order_items') }} oi
INNER JOIN {{ ref('stg_orders') }} o
    ON oi.order_id = o.order_id

{% if is_incremental() %}
WHERE o.order_timestamp >= (
    SELECT COALESCE(DATEADD(day, -3, MAX(order_timestamp)), '1900-01-01'::TIMESTAMP_NTZ)
    FROM {{ this }}
)
{% endif %}