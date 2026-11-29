{% snapshot snap_restaurant %}

{{
    config(
      target_database='SNOWSHIELDRAG',
      target_schema='SNAPSHOTS',
      unique_key='restaurant_id',
      strategy='check',
      check_cols=['restaurant_name', 'city', 'locality', 'rating', 'avg_cost_for_two', 'cuisine'],
      invalidate_hard_deletes=True
    )
}}

SELECT
    restaurant_id,
    restaurant_name,
    city,
    locality,
    rating,
    rating_count,
    avg_cost_for_two,
    cuisine,
    license_no,
    address
FROM {{ ref('stg_restaurant') }}

{% endsnapshot %}