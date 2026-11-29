SELECT
    restaurant_id,
    COALESCE(restaurant_name, 'Unknown')                    AS restaurant_name,
    COALESCE(city, 'Unknown')                               AS city,
    COALESCE(locality, 'Unknown')                           AS locality,
    rating,
    COALESCE(rating_count, 0)                               AS rating_count,
    avg_cost_for_two,
    CASE
        WHEN avg_cost_for_two IS NULL THEN 'Unknown'
        WHEN avg_cost_for_two <= 300 THEN 'Budget'
        WHEN avg_cost_for_two <= 700 THEN 'Mid-Range'
        ELSE 'Premium'
    END                                                     AS price_tier,
    COALESCE(NULLIF(cuisine, ''), 'Various')                AS cuisine,
    license_no,
    address,
    dbt_valid_from                                          AS effective_from
FROM {{ ref('snap_restaurant') }}
WHERE dbt_valid_to IS NULL