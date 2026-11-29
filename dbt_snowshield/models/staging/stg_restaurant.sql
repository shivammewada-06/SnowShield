
-- clean and transform the restaurant data
SELECT
    TRY_TO_NUMBER(TRIM(id))                                                     AS restaurant_id,
    NULLIF(INITCAP(TRIM(name)),'')                                              AS restaurant_name,
    NULLIF(INITCAP(TRIM(SPLIT_PART(city, ',', -1))), '')                        AS city,
    CASE
    WHEN CONTAINS(city, ',') THEN NULLIF(INITCAP(TRIM(SPLIT_PART(city, ',', 1))), '')
    ELSE NULL
    END                                                                         AS locality,
    TRY_TO_DECIMAL(TRIM(rating), 3, 1)                                          AS rating,
    TRY_TO_NUMBER(REGEXP_REPLACE(rating_count, '[^0-9]', ''))                   AS rating_count,
    TRY_TO_DECIMAL(REGEXP_REPLACE(cost, '[^0-9.]', ''), 10, 2)                  AS avg_cost_for_two,
    TRIM(cuisine)                                                               AS cuisine,
    NULLIF(TRIM(lic_no), '')                                                    AS license_no,
    TRIM(link)                                                                  AS restaurant_url,
    TRIM(address)                                                               AS address
FROM {{ source('raw', 'restaurant') }}
WHERE TRY_TO_NUMBER(TRIM(id)) IS NOT NULL

-- handling duplicates by keeping the row with the highest rating_count and rating

QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRY_TO_NUMBER(TRIM(id))
    ORDER BY TRY_TO_NUMBER(REGEXP_REPLACE(rating_count, '[^0-9]', '')) DESC NULLS LAST,
             TRY_TO_DECIMAL(TRIM(rating), 3, 1) DESC NULLS LAST
) = 1