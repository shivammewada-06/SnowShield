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
    COUNT(order_id)                                             AS delivered_orders_count,
    ROUND(AVG(delivery_time_min), 1)                            AS avg_delivery_time_min,
    MEDIAN(delivery_time_min)                                   AS median_delivery_time_min,
    MAX(delivery_time_min)                                      AS max_delivery_time_min,
    COUNT_IF(delivery_time_min <= 30)                           AS fast_deliveries_under_30m,
    COUNT_IF(delivery_time_min > 30 AND delivery_time_min <= 45) AS on_time_deliveries_31_to_45m,
    COUNT_IF(delivery_time_min > 45)                            AS sla_breached_over_45m,
    ROUND(DIV0(COUNT_IF(delivery_time_min <= 45) * 100.0, COUNT(order_id)), 2) AS sla_compliance_pct
FROM {{ ref('fct_orders') }}
WHERE is_delivered = TRUE
  AND delivery_time_min IS NOT NULL

{% if is_incremental() %}
  AND order_date >= (
      SELECT COALESCE(DATEADD(day, -3, MAX(order_date)), '1900-01-01'::DATE)
      FROM {{ this }}
  )
{% endif %}

GROUP BY order_date, city