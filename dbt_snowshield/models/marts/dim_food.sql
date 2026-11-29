WITH menu_stats AS (
    SELECT
        food_id,
        COUNT(DISTINCT restaurant_id)   AS restaurants_offering_count,
        ROUND(AVG(menu_price), 2)       AS avg_menu_price,
        MIN(menu_price)                 AS min_menu_price,
        MAX(menu_price)                 AS max_menu_price
    FROM {{ ref('stg_menu') }}
    GROUP BY food_id
)

SELECT
    f.food_id,
    COALESCE(f.food_name, 'Unknown Dish')                 AS food_name,
    COALESCE(f.diet_type, 'Unknown')                      AS diet_type,
    COALESCE(m.restaurants_offering_count, 0)             AS restaurants_offering_count,
    m.avg_menu_price,
    m.min_menu_price,
    m.max_menu_price
FROM {{ ref('stg_food') }} f
LEFT JOIN menu_stats m
    ON f.food_id = m.food_id