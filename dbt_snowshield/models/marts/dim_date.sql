WITH date_bounds AS (
    SELECT
        COALESCE(MIN(order_date), '2022-01-01'::DATE) AS start_date,
        COALESCE(MAX(order_date), CURRENT_DATE())     AS end_date
    FROM {{ ref('fct_orders') }}
),

date_spine AS (
    SELECT
        DATEADD(day, ROW_NUMBER() OVER (ORDER BY NULL) - 1, b.start_date) AS date_day
    FROM date_bounds b,
    TABLE(GENERATOR(ROWCOUNT => 4000))
    QUALIFY date_day <= b.end_date
)

SELECT
    date_day,
    YEAR(date_day)                                              AS year_number,
    QUARTER(date_day)                                           AS quarter_number,
    'Q' || QUARTER(date_day)                                    AS quarter_name,
    MONTH(date_day)                                             AS month_number,
    TO_CHAR(date_day, 'MMMM')                                   AS month_name,
    TO_CHAR(date_day, 'YYYY-MM')                                AS year_month,
    WEEKISO(date_day)                                           AS week_of_year,
    DAY(date_day)                                               AS day_of_month,
    DAYOFWEEKISO(date_day)                                      AS day_of_week_iso,
    DAYNAME(date_day)                                           AS day_name,
    CASE WHEN DAYOFWEEKISO(date_day) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend
FROM date_spine