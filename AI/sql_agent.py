import os
import re
import pandas as pd
import snowflake.connector
from dotenv import load_dotenv
from llm_helper import generate_text

load_dotenv()

SCHEMA_CONTEXT = """
Database: SNOWSHIELDRAG | Schema: MARTS
Exact Tables & Columns:
1. DIM_DATE (DATE_DAY, YEAR_NUMBER, QUARTER_NUMBER, QUARTER_NAME, MONTH_NUMBER, MONTH_NAME, YEAR_MONTH, WEEK_OF_YEAR, DAY_OF_MONTH, DAY_OF_WEEK_ISO, DAY_NAME, IS_WEEKEND)
2. DIM_FOOD (FOOD_ID, FOOD_NAME, DIET_TYPE, RESTAURANTS_OFFERING_COUNT, AVG_MENU_PRICE, MIN_MENU_PRICE, MAX_MENU_PRICE)
3. DIM_RESTAURANT (RESTAURANT_ID, RESTAURANT_NAME, CITY, LOCALITY, RATING, RATING_COUNT, AVG_COST_FOR_TWO, PRICE_TIER, CUISINE, LICENSE_NO, ADDRESS, EFFECTIVE_FROM)
4. DIM_USERS (USER_ID, USER_NAME, EMAIL, AGE, AGE_GROUP, GENDER, MARITAL_STATUS, OCCUPATION, MONTHLY_INCOME, EDUCATION, FAMILY_SIZE)
5. FCT_ORDERS (ORDER_ID, ORDER_TIMESTAMP, ORDER_DATE, ORDER_HOUR, USER_ID, RESTAURANT_ID, CITY, CUISINE, ITEMS_COUNT, SALES_QTY, SUBTOTAL, DISCOUNT, NET_ITEM_REVENUE, DELIVERY_FEE, GST, GROSS_SALES_AMOUNT, CURRENCY, PAYMENT_METHOD, ORDER_STATUS, IS_DELIVERED, CUSTOMER_RATING, DELIVERY_TIME_MIN)
6. FCT_ORDER_ITEMS (ORDER_ITEM_ID, ORDER_ID, ORDER_TIMESTAMP, ORDER_DATE, USER_ID, RESTAURANT_ID, FOOD_ID, UNIT_PRICE, QUANTITY, LINE_AMOUNT, ORDER_STATUS)
7. FCT_REVIEWS (REVIEW_ID, ORDER_ID, USER_ID, RESTAURANT_ID, RESTAURANT_NAME, CITY, LOCALITY, CUISINE, REVIEW_RATING, SENTIMENT_CATEGORY, REVIEW_COMMENT, HAS_COMMENT, REVIEW_DATE)
8. MART_DAILY_CITY_REVENUE (ORDER_DATE, CITY, TOTAL_ORDERS, DELIVERED_ORDERS, CANCELLED_ORDERS, CANCELLATION_RATE_PCT, ACTIVE_CUSTOMERS, TOTAL_ITEMS_SOLD, TOTAL_GROSS_REVENUE, TOTAL_NET_REVENUE, TOTAL_DISCOUNT_GIVEN, AVG_ORDER_VALUE)
9. MART_DELIVERY_SLA (ORDER_DATE, CITY, DELIVERED_ORDERS_COUNT, AVG_DELIVERY_TIME_MIN, MEDIAN_DELIVERY_TIME_MIN, MAX_DELIVERY_TIME_MIN, FAST_DELIVERIES_UNDER_30M, ON_TIME_DELIVERIES_31_TO_45M, SLA_BREACHED_OVER_45M, SLA_COMPLIANCE_PCT)
10. MART_RESTAURANT_PERFORMANCE (RESTAURANT_ID, RESTAURANT_NAME, CITY, LOCALITY, CUISINE, PRICE_TIER, CATALOG_RATING, TOTAL_ORDERS, DELIVERED_ORDERS, CANCELLED_ORDERS, CANCELLATION_RATE_PCT, UNIQUE_CUSTOMERS, TOTAL_GROSS_REVENUE, AVG_ORDER_VALUE, AVG_DELIVERY_TIME_MIN, LAST_ORDER_DATE, TOTAL_REVIEWS, AVG_CUSTOMER_REVIEW_RATING)
11. MART_REVIEW_INSIGHTS (RESTAURANT_ID, RESTAURANT_NAME, CITY, CUISINE, TOTAL_REVIEWS, AVG_RATING, POSITIVE_REVIEWS, NEUTRAL_REVIEWS, NEGATIVE_REVIEWS, POSITIVE_SENTIMENT_PCT, NEGATIVE_SENTIMENT_PCT, FIVE_STAR_COUNT, ONE_STAR_COUNT, WRITTEN_COMMENTS_COUNT, LATEST_REVIEW_DATE)

CRITICAL SQL RULES:
- Always qualify table names with MARTS.<TABLE_NAME>.
- Prefer pre-aggregated MART_* tables when applicable.
- MART_DAILY_CITY_REVENUE and MART_DELIVERY_SLA have a DAILY grain (one row per city per ORDER_DATE). For overall city rankings or totals, ALWAYS use GROUP BY CITY with SUM(...) or AVG(...). Never select ungrouped rows when ranking cities.
- When filtering restaurant reviews or low-rated restaurants, filter WHERE TOTAL_REVIEWS > 0 or WRITTEN_COMMENTS_COUNT > 0 if customer feedback is relevant.
"""


def get_readonly_conn():
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role="APP_BI_READER_ROLE",
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database="SNOWSHIELDRAG",
        schema="MARTS",
        login_timeout=15,
        network_timeout=30,
    )


def validate_safe_sql(sql: str) -> str:
    cleaned = re.sub(r"```sql|```", "", sql, flags=re.IGNORECASE).strip().rstrip(";")
    forbidden = r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|MERGE)\b"
    if re.search(forbidden, cleaned, flags=re.IGNORECASE):
        raise ValueError("Security Block: Only read-only SELECT queries are permitted.")
    if not cleaned.upper().startswith(("SELECT", "WITH")):
        raise ValueError("Security Block: Query must start with SELECT or WITH.")
    if "LIMIT" not in cleaned.upper():
        cleaned += "\nLIMIT 50"
    return cleaned


def run_text_to_sql(question: str) -> dict:
    prompt = f"""
    Convert the analytical question into a valid Snowflake SQL query using ONLY the schema and rules below.
    Return ONLY raw SQL, no markdown fences or explanation.

    {SCHEMA_CONTEXT}

    Analytical Question: {question}
    """
    raw_sql = generate_text(prompt)

    conn = get_readonly_conn()
    try:
        safe_sql = validate_safe_sql(raw_sql)
        df = pd.read_sql(safe_sql, conn)
    except Exception as first_err:
        fix_prompt = f"""
        Fix this Snowflake SQL that failed with error: {first_err}
        SQL: {raw_sql}
        Schema & Rules:
        {SCHEMA_CONTEXT}
        Return ONLY raw SQL.
        """
        fixed_sql = generate_text(fix_prompt)
        safe_sql = validate_safe_sql(fixed_sql)
        df = pd.read_sql(safe_sql, conn)
    finally:
        conn.close()

    return {
        "sql": safe_sql,
        "dataframe": df,
        "markdown_table": df.head(20).to_markdown(index=False) if not df.empty else "No rows returned.",
    }