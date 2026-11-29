{{
    config(
        materialized='incremental',
        unique_key=['order_date', 'city'],
        incremental_strategy='merge',
        cluster_by=['order_date']
    )
}}

SELECT
    order_date,
    city,
    COUNT(order_id)                                             AS total_orders,
    COUNT_IF(is_delivered)                                      AS delivered_orders,
    COUNT_IF(order_status = 'CANCELLED')                        AS cancelled_orders,
    ROUND(DIV0(COUNT_IF(order_status = 'CANCELLED') * 100.0, COUNT(order_id)), 2) AS cancellation_rate_pct,
    COUNT(DISTINCT user_id)                                     AS active_customers,
    SUM(items_count)                                            AS total_items_sold,
    ROUND(SUM(gross_sales_amount), 2)                           AS total_gross_revenue,
    ROUND(SUM(net_item_revenue), 2)                             AS total_net_revenue,
    ROUND(SUM(discount), 2)                                     AS total_discount_given,
    ROUND(DIV0(SUM(gross_sales_amount), COUNT(order_id)), 2)    AS avg_order_value
FROM {{ ref('fct_orders') }}

{% if is_incremental() %}
WHERE order_date >= (
    SELECT COALESCE(DATEADD(day, -3, MAX(order_date)), '1900-01-01'::DATE)
    FROM {{ this }}
)
{% endif %}

GROUP BY order_date, city