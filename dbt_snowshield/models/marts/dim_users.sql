SELECT
    user_id,
    COALESCE(user_name, 'Unknown')          AS user_name,
    email,
    age,
    CASE
        WHEN age IS NULL THEN 'Unknown'
        WHEN age < 20 THEN 'Under 20'
        WHEN age BETWEEN 20 AND 29 THEN '20-29'
        WHEN age BETWEEN 30 AND 39 THEN '30-39'
        WHEN age BETWEEN 40 AND 49 THEN '40-49'
        ELSE '50+'
    END                                     AS age_group,
    COALESCE(gender, 'Unknown')             AS gender,
    COALESCE(marital_status, 'Unknown')     AS marital_status,
    COALESCE(occupation, 'Unknown')         AS occupation,
    COALESCE(monthly_income, 'Unknown')     AS monthly_income,
    COALESCE(education, 'Unknown')          AS education,
    family_size
FROM {{ ref('stg_users') }}