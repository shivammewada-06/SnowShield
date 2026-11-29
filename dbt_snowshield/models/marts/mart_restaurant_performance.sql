WITH order_metrics AS (
    SELECT
        restaurant_id,
        COUNT(order_id)                                         AS total_orders,
        COUNT_IF(is_delivered)                                  AS delivered_orders,
        COUNT_IF(order_status = 'CANCELLED')                    AS cancelled_orders,
        ROUND(DIV0(COUNT_IF(order_status = 'CANCELLED') * 100.0, COUNT(order_id)), 2) AS cancellation_rate_pct,
        COUNT(DISTINCT user_id)                                 AS unique_customers,
        ROUND(SUM(gross_sales_amount), 2)                       AS total_gross_revenue,
        ROUND(DIV0(SUM(gross_sales_amount), COUNT(order_id)), 2) AS avg_order_value,
        ROUND(AVG(CASE WHEN is_delivered THEN delivery_time_min END), 1) AS avg_delivery_time_min,
        MAX(order_date)                                         AS last_order_date
    FROM {{ ref('fct_orders') }}
    GROUP BY restaurant_id
),

review_metrics AS (
    SELECT
        restaurant_id,
        COUNT(review_id)                                        AS total_reviews,
        ROUND(AVG(review_rating), 2)                            AS avg_customer_review_rating
    FROM {{ ref('fct_reviews') }}
    GROUP BY restaurant_id
)

SELECT
    r.restaurant_id,
    r.restaurant_name,
    r.city,
    r.locality,
    r.cuisine,
    r.price_tier,
    r.rating                                                    AS catalog_rating,
    COALESCE(o.total_orders, 0)                                 AS total_orders,
    COALESCE(o.delivered_orders, 0)                             AS delivered_orders,
    COALESCE(o.cancelled_orders, 0)                             AS cancelled_orders,
    COALESCE(o.cancellation_rate_pct, 0)                        AS cancellation_rate_pct,
    COALESCE(o.unique_customers, 0)                             AS unique_customers,
    COALESCE(o.total_gross_revenue, 0)                          AS total_gross_revenue,
    COALESCE(o.avg_order_value, 0)                              AS avg_order_value,
    o.avg_delivery_time_min,
    o.last_order_date,
    COALESCE(rev.total_reviews, 0)                              AS total_reviews,
    rev.avg_customer_review_rating
FROM {{ ref('dim_restaurant') }} r
LEFT JOIN order_metrics o
    ON r.restaurant_id = o.restaurant_id
LEFT JOIN review_metrics rev
    ON r.restaurant_id = rev.restaurant_id