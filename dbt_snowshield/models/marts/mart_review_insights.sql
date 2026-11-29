SELECT
    restaurant_id,
    MAX(restaurant_name)                                        AS restaurant_name,
    MAX(city)                                                   AS city,
    MAX(cuisine)                                                AS cuisine,
    COUNT(review_id)                                            AS total_reviews,
    ROUND(AVG(review_rating), 2)                                AS avg_rating,
    COUNT_IF(sentiment_category = 'Positive')                   AS positive_reviews,
    COUNT_IF(sentiment_category = 'Neutral')                    AS neutral_reviews,
    COUNT_IF(sentiment_category = 'Negative')                   AS negative_reviews,
    ROUND(DIV0(COUNT_IF(sentiment_category = 'Positive') * 100.0, COUNT(review_id)), 2) AS positive_sentiment_pct,
    ROUND(DIV0(COUNT_IF(sentiment_category = 'Negative') * 100.0, COUNT(review_id)), 2) AS negative_sentiment_pct,
    COUNT_IF(review_rating = 5)                                 AS five_star_count,
    COUNT_IF(review_rating = 1)                                 AS one_star_count,
    COUNT_IF(has_comment)                                       AS written_comments_count,
    MAX(review_date)                                            AS latest_review_date
FROM {{ ref('fct_reviews') }}
GROUP BY restaurant_id