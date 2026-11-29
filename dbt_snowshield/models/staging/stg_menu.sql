SELECT
    MD5(
        TRIM(menu_id) || '|' ||
        TRY_TO_NUMBER(TRIM(r_id))::VARCHAR || '|' ||
        UPPER(TRIM(f_id))
    )                                                               AS menu_sk,
    TRIM(menu_id)                                                   AS menu_id,
    TRY_TO_NUMBER(TRIM(r_id))                                       AS restaurant_id,
    UPPER(TRIM(f_id))                                               AS food_id,
    NULLIF(TRIM(cuisine), '')                                       AS cuisine,
    TRY_TO_DECIMAL(REGEXP_REPLACE(price, '[^0-9.]', ''), 10, 2)     AS menu_price
FROM {{ source('raw', 'menu') }}
WHERE TRIM(menu_id) IS NOT NULL
  AND TRY_TO_NUMBER(TRIM(r_id)) IS NOT NULL
  AND TRIM(f_id) IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRIM(menu_id), TRY_TO_NUMBER(TRIM(r_id)), UPPER(TRIM(f_id))
    ORDER BY TRY_TO_DECIMAL(REGEXP_REPLACE(price, '[^0-9.]', ''), 10, 2) DESC NULLS LAST
) = 1