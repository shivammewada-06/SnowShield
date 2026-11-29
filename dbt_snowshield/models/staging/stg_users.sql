SELECT
    TRY_TO_NUMBER(TRIM(user_id))                        AS user_id,
    NULLIF(INITCAP(TRIM(name)), '')                     AS user_name,
    NULLIF(LOWER(TRIM(email)), '')                      AS email,
    TRY_TO_NUMBER(TRIM(age))                            AS age,
    NULLIF(INITCAP(TRIM(gender)), '')                   AS gender,
    NULLIF(INITCAP(TRIM(marital_status)), '')           AS marital_status,
    NULLIF(INITCAP(TRIM(occupation)), '')               AS occupation,
    NULLIF(TRIM(monthly_income), '')                    AS monthly_income,
    NULLIF(TRIM(education), '')                         AS education,
    TRY_TO_NUMBER(TRIM(family_size))                    AS family_size
FROM {{ source('raw', 'users') }}
WHERE TRY_TO_NUMBER(TRIM(user_id)) IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRY_TO_NUMBER(TRIM(user_id))
    ORDER BY TRIM(email) DESC NULLS LAST
) = 1