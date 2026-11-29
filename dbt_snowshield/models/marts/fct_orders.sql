{{
    config(
        materialized='incremental',
        unique_key='order_id',
        incremental_strategy='merge',
        on_schema_change = 'append_new_columns',
        cluster_by=['order_date']
    )
}}

SELECT
    o.order_id,
    o.order_timestamp,
    o.order_date,
    EXTRACT(HOUR FROM o.order_timestamp)                    AS order_hour,
    o.user_id,
    o.restaurant_id,
    COALESCE(o.restaurant_city, r.city, 'Unknown')          AS city,
    COALESCE(o.cuisine, r.cuisine, 'Various')               AS cuisine,
    o.items_count,
    o.sales_qty,
    o.subtotal,
    o.discount,
    (o.subtotal - o.discount)                               AS net_item_revenue,
    o.delivery_fee,
    o.gst,
    o.sales_amount                                          AS gross_sales_amount,
    COALESCE(o.currency, 'INR')                             AS currency,
    COALESCE(o.payment_method, 'Unknown')                   AS payment_method,
    COALESCE(o.order_status, 'UNKNOWN')                     AS order_status,
    CASE WHEN o.order_status = 'DELIVERED' THEN TRUE ELSE FALSE END AS is_delivered,
    o.customer_rating,
    o.delivery_time_min
FROM {{ ref('stg_orders') }} o
LEFT JOIN {{ ref('dim_restaurant') }} r
    ON o.restaurant_id = r.restaurant_id

{% if is_incremental() %}
WHERE o.order_timestamp >= (
    SELECT COALESCE(DATEADD(day, -3, MAX(order_timestamp)), '1900-01-01'::TIMESTAMP_NTZ)
    FROM {{ this }}
)
{% endif %}