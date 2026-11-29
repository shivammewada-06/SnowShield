import os
import re
import snowflake.connector
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()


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


def _build_entity_filter(restaurant_names: list[str] | None, city: str | None):
    clauses = []
    params = []
    if restaurant_names:
        placeholders = ", ".join(["%s"] * len(restaurant_names))
        clauses.append(f"UPPER(RESTAURANT_NAME) IN ({placeholders})")
        params.extend([r.strip().upper() for r in restaurant_names])
    if city:
        clauses.append("UPPER(CITY) = %s")
        params.append(city.strip().upper())
    return clauses, params


def _keyword_fallback_search(conn, question: str, top_k: int, restaurant_names=None, city=None) -> list:
    stop = {"what", "which", "about", "their", "with", "from", "customers", "reviews", "giving", "ratings", "lowest", "highest"}
    keywords = [w for w in re.findall(r"[a-zA-Z]{4,}", question.lower()) if w not in stop][:5]

    where_clauses, params = _build_entity_filter(restaurant_names, city)
    if keywords:
        kw_sql = "(" + " OR ".join(["ENRICHED_TEXT ILIKE %s" for _ in keywords]) + ")"
        where_clauses.append(kw_sql)
        params.extend([f"%{kw}%" for kw in keywords])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    sql = f"""
        SELECT REVIEW_ID, RESTAURANT_NAME, CITY, CUISINE, REVIEW_RATING, ENRICHED_TEXT, 0.75 AS SIMILARITY_SCORE
        FROM MARTS.REVIEW_EMBEDDINGS
        {where_sql}
        ORDER BY REVIEW_RATING ASC
        LIMIT {top_k};
    """
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()

    # If strict entity+keyword filter returned 0 rows, relax keyword filter to keep entity match
    if not rows and (restaurant_names or city):
        ent_clauses, ent_params = _build_entity_filter(restaurant_names, city)
        cur.execute(f"""
            SELECT REVIEW_ID, RESTAURANT_NAME, CITY, CUISINE, REVIEW_RATING, ENRICHED_TEXT, 0.72 AS SIMILARITY_SCORE
            FROM MARTS.REVIEW_EMBEDDINGS
            WHERE {' AND '.join(ent_clauses)}
            ORDER BY REVIEW_RATING ASC
            LIMIT {top_k};
        """, ent_params)
        rows = cur.fetchall()

    cur.close()
    return rows


def run_review_rag(
    question: str,
    restaurant_names: list[str] | None = None,
    city: str | None = None,
    top_k: int = 8,
) -> dict:
    conn = get_readonly_conn()
    search_mode = "Vector Cosine Similarity"
    where_clauses, filter_params = _build_entity_filter(restaurant_names, city)
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    try:
        try:
            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
            emb_resp = client.models.embed_content(
                model="gemini-embedding-001",
                contents=question,
                config=types.EmbedContentConfig(output_dimensionality=768),
            )
            query_vec = str(emb_resp.embeddings[0].values)

            search_sql = f"""
                SELECT 
                    REVIEW_ID, RESTAURANT_NAME, CITY, CUISINE, REVIEW_RATING, ENRICHED_TEXT,
                    VECTOR_COSINE_SIMILARITY(
                        EMBEDDING,
                        PARSE_JSON(%s)::VECTOR(FLOAT, 768)
                    ) AS SIMILARITY_SCORE
                FROM MARTS.REVIEW_EMBEDDINGS
                {where_sql}
                ORDER BY SIMILARITY_SCORE DESC
                LIMIT {top_k};
            """
            cur = conn.cursor()
            cur.execute(search_sql, [query_vec] + filter_params)
            rows = cur.fetchall()
            cur.close()
        except Exception as emb_err:
            if "429" in str(emb_err) or "RESOURCE_EXHAUSTED" in str(emb_err):
                search_mode = "Keyword Retrieval Fallback"
                rows = _keyword_fallback_search(conn, question, top_k, restaurant_names, city)
            else:
                raise emb_err
    finally:
        conn.close()

    sources = []
    for r in rows:
        rev_id, rest_name, r_city, cuisine, rating, text, score = r
        sources.append({
            "review_id": rev_id,
            "restaurant": rest_name,
            "city": r_city,
            "rating": rating,
            "similarity": round(float(score), 4),
            "text": text,
        })

    return {
        "search_mode": search_mode,
        "entity_filter": restaurant_names or [],
        "sources": sources,
    }