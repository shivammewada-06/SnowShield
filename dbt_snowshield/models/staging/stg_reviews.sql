SELECT
    review_id,
    order_id,
    user_id,
    restaurant_id,
    rating                              AS review_rating,
    NULLIF(TRIM(comment), '')           AS review_comment,
    review_date
FROM {{ source('raw', 'reviews') }}
WHERE review_id IS NOT NULL
  AND rating BETWEEN 1 AND 5
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY review_id
    ORDER BY review_date DESC NULLS LAST, LENGTH(TRIM(comment)) DESC NULLS LAST
) = 1