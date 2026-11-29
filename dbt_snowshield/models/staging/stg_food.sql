SELECT
    UPPER(TRIM(f_id))                         AS food_id,
    NULLIF(INITCAP(TRIM(item)), '')           AS food_name,
    NULLIF(INITCAP(TRIM(veg_or_non_veg)),'')  AS diet_type
FROM {{ source('raw', 'food') }}
WHERE TRIM(f_id) IS NOT NULL