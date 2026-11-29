import os
import time
import snowflake.connector
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

BATCH_SIZE = 100
TARGET_ROWS = 900  # Matches free-tier daily quota (1,000 items/day)


def get_snowflake_conn():
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role=os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database="SNOWSHIELDRAG",
        schema="MARTS",
        login_timeout=15,
        network_timeout=60,
    )


def format_enriched_review(row) -> str:
    rev_id, rest_id, rest_name, city, locality, cuisine, rating, sentiment, comment, rev_date = row
    return (
        f"Restaurant: {rest_name} ({cuisine}) | "
        f"Location: {locality}, {city} | "
        f"Date: {rev_date} | "
        f"Rating: {rating}/5 ({sentiment}) | "
        f"Customer Review: {comment}"
    )


def main():
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    conn = get_snowflake_conn()
    cur = conn.cursor()

    try:
        # Fetch only un-embedded reviews with written comments (idempotent)
        fetch_sql = f"""
            SELECT 
                r.REVIEW_ID,
                r.RESTAURANT_ID,
                r.RESTAURANT_NAME,
                r.CITY,
                r.LOCALITY,
                r.CUISINE,
                r.REVIEW_RATING,
                r.SENTIMENT_CATEGORY,
                r.REVIEW_COMMENT,
                r.REVIEW_DATE
            FROM MARTS.FCT_REVIEWS r
            LEFT JOIN MARTS.REVIEW_EMBEDDINGS e
                ON r.REVIEW_ID = e.REVIEW_ID
            WHERE r.HAS_COMMENT = TRUE
              AND e.REVIEW_ID IS NULL
            LIMIT {TARGET_ROWS};
        """
        cur.execute(fetch_sql)
        rows = cur.fetchall()
        print(f"Fetched {len(rows)} un-embedded reviews to process.")

        if not rows:
            print("All target reviews are already embedded. Nothing to do!")
            return

        total_inserted = 0
        for i in range(0, len(rows), BATCH_SIZE):
            batch = rows[i : i + BATCH_SIZE]
            texts = [format_enriched_review(r) for r in batch]

            # Generate 768-dim embeddings in one batch request
            try:
                response = client.models.embed_content(
                model="gemini-embedding-001",
                contents=texts,
                config=types.EmbedContentConfig(output_dimensionality=768),
                )
            except Exception as api_err:
                if "429" in str(api_err) or "RESOURCE_EXHAUSTED" in str(api_err):
                    print(
                        f"Daily/minute Gemini embedding quota reached after {total_inserted} rows. "
                        "Committed progress is safely saved in Snowflake; remaining rows will resume on the next scheduled run."
                    )
                    break
                raise api_err

            # Build single multi-row UNION ALL insert (1 network round-trip per 100 rows)
            select_clauses = []
            params = []
            for r, emb_obj, enriched_text in zip(batch, response.embeddings, texts):
                select_clauses.append(
                    "SELECT %s, %s, %s, %s, %s, %s, %s, %s, PARSE_JSON(%s)::VECTOR(FLOAT, 768)"
                )
                params.extend([
                    r[0],                  # REVIEW_ID
                    r[1],                  # RESTAURANT_ID
                    r[2],                  # RESTAURANT_NAME
                    r[3],                  # CITY
                    r[5],                  # CUISINE
                    r[6],                  # REVIEW_RATING
                    r[7],                  # SENTIMENT_CATEGORY
                    enriched_text,         # ENRICHED_TEXT
                    str(emb_obj.values),   # EMBEDDING
                ])

            bulk_insert_sql = f"""
                INSERT INTO MARTS.REVIEW_EMBEDDINGS (
                    REVIEW_ID, RESTAURANT_ID, RESTAURANT_NAME, CITY, CUISINE,
                    REVIEW_RATING, SENTIMENT_CATEGORY, ENRICHED_TEXT, EMBEDDING
                )
                {' UNION ALL '.join(select_clauses)}
            """
            cur.execute(bulk_insert_sql, params)
            conn.commit()

            total_inserted += len(batch)
            print(f"Inserted batch {i // BATCH_SIZE + 1} ({total_inserted}/{len(rows)})")
            time.sleep(62)

        # Verify total count in table
        cur.execute("SELECT COUNT(*) FROM MARTS.REVIEW_EMBEDDINGS;")
        grand_total = cur.fetchone()[0]
        print(f"Done! Total vectors now in MARTS.REVIEW_EMBEDDINGS: {grand_total}")

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()