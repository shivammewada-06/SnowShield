from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator

# Container paths configured in Dockerfile & docker-compose.yml
DBT_PROJECT_DIR = "/opt/airflow/dbt_snowshield"
DBT_BIN = "/opt/airflow/dbt_venv/bin/dbt"
AI_DIR = "/opt/airflow/ai"

default_args = {
    "owner": "shivam_mewada",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="snowshield_elt_pipeline",
    default_args=default_args,
    description="End-to-End ELT & AI Pipeline: S3 -> Snowflake RAW -> dbt (WAP) -> Snapshots -> Galaxy Marts -> Vector Embeddings",
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["snowshield", "snowflake", "dbt", "vector-rag", "production"],
) as dag:

    # 1. Snowflake Connection & Warehouse Health Check
    verify_snowflake = SQLExecuteQueryOperator(
        task_id="verify_snowflake_connection",
        conn_id="snowflake_default",
        sql="SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE();",
    )

    # 2. S3 -> Snowflake RAW Incremental Ingestion
    ingest_s3_to_raw = SQLExecuteQueryOperator(
        task_id="ingest_s3_to_raw",
        conn_id="snowflake_default",
        sql="""
        USE DATABASE SNOWSHIELDRAG;
        USE SCHEMA RAW;

        COPY INTO ORDERS FROM @SNOWSHIELD_RAW_STAGE/orders/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';

        COPY INTO ORDER_ITEMS FROM @SNOWSHIELD_RAW_STAGE/order_items/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';

        COPY INTO REVIEWS FROM @SNOWSHIELD_RAW_STAGE/reviews/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';

        COPY INTO USERS FROM @SNOWSHIELD_RAW_STAGE/users/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';

        COPY INTO RESTAURANT FROM @SNOWSHIELD_RAW_STAGE/restaurant/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';

        COPY INTO MENU FROM @SNOWSHIELD_RAW_STAGE/menu/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';

        COPY INTO FOOD FROM @SNOWSHIELD_RAW_STAGE/food/
            FILE_FORMAT = (FORMAT_NAME = 'SNOWSHIELD_CSV_GZIP_FORMAT') ON_ERROR = 'CONTINUE';
        """,
    )

    # 3. WRITE: Build Staging Views
    dbt_run_staging = BashOperator(
        task_id="dbt_run_staging",
        bash_command=f"cd {DBT_PROJECT_DIR} && {DBT_BIN} run --select staging --profiles-dir {DBT_PROJECT_DIR}",
    )

    # 4. AUDIT (WAP Quality Gate): Staging Tests
    dbt_test_staging = BashOperator(
        task_id="dbt_test_staging",
        bash_command=f"cd {DBT_PROJECT_DIR} && {DBT_BIN} test --select staging --profiles-dir {DBT_PROJECT_DIR}",
    )

    # 5. SCD TYPE 2: Capture Historical Restaurant Changes
    dbt_snapshot = BashOperator(
        task_id="dbt_snapshot",
        bash_command=f"cd {DBT_PROJECT_DIR} && {DBT_BIN} snapshot --profiles-dir {DBT_PROJECT_DIR}",
    )

    # 6. PUBLISH: Build Galaxy Schema (Dims + Incremental Facts + KPI Marts)
    dbt_run_marts = BashOperator(
        task_id="dbt_run_marts",
        bash_command=f"cd {DBT_PROJECT_DIR} && {DBT_BIN} run --select marts --profiles-dir {DBT_PROJECT_DIR}",
    )

    # 7. FINAL VALIDATION: Verify Marts Primary Keys & Integrity
    dbt_test_marts = BashOperator(
        task_id="dbt_test_marts",
        bash_command=f"cd {DBT_PROJECT_DIR} && {DBT_BIN} test --select marts --profiles-dir {DBT_PROJECT_DIR}",
    )

   # 8. AI LAYER SYNC: Incrementally embed new validated reviews into MARTS.REVIEW_EMBEDDINGS
    sync_ai_vector_embeddings = BashOperator(
        task_id="sync_ai_vector_embeddings",
        bash_command="/opt/airflow/dbt_venv/bin/python /opt/airflow/ai/enrich_reviews.py",
    )

    # End-to-End Dependency Graph
    (
        verify_snowflake
        >> ingest_s3_to_raw
        >> dbt_run_staging
        >> dbt_test_staging
        >> dbt_snapshot
        >> dbt_run_marts
        >> dbt_test_marts
        >> sync_ai_vector_embeddings
    )