{{
    config(
        materialized='incremental',
        unique_key='review_id',
        incremental_strategy='merge',
        cluster_by=['review_date']
    )
}}

SELECT
    rev.review_id,
    rev.order_id,
    rev.user_id,
    rev.restaurant_id,
    COALESCE(r.restaurant_name, 'Unknown Restaurant')       AS restaurant_name,
    COALESCE(r.city, 'Unknown')                             AS city,
    COALESCE(r.locality, 'Unknown')                         AS locality,
    COALESCE(r.cuisine, 'Various')                          AS cuisine,
    rev.review_rating,
    CASE
        WHEN rev.review_rating >= 4 THEN 'Positive'
        WHEN rev.review_rating = 3 THEN 'Neutral'
        ELSE 'Negative'
    END                                                     AS sentiment_category,
    rev.review_comment,
    CASE WHEN rev.review_comment IS NOT NULL THEN TRUE ELSE FALSE END AS has_comment,
    rev.review_date
FROM {{ ref('stg_reviews') }} rev
LEFT JOIN {{ ref('dim_restaurant') }} r
    ON rev.restaurant_id = r.restaurant_id

{% if is_incremental() %}
WHERE rev.review_date >= (
    SELECT COALESCE(DATEADD(day, -3, MAX(review_date)), '1900-01-01'::DATE)
    FROM {{ this }}
)
{% endif %}