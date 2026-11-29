<div align="center">

# ❄️ SnowShield

### Cloud ELT Warehouse, Executive BI & Hybrid Agentic AI Platform

*One governed Snowflake warehouse that answers both **"What happened?"** and **"Why did it happen?"***

[![Snowflake](https://img.shields.io/badge/Snowflake-Data_Cloud-29B5E8?logo=snowflake&logoColor=white)](https://www.snowflake.com/)
[![dbt Core](https://img.shields.io/badge/dbt-Core_ELT-FF694B?logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![Apache Airflow](https://img.shields.io/badge/Apache_Airflow-2.10.2-017CEE?logo=apacheairflow&logoColor=white)](https://airflow.apache.org/)
[![AWS S3](https://img.shields.io/badge/AWS-S3_Storage-569A31?logo=amazons3&logoColor=white)](https://aws.amazon.com/s3/)
[![Power BI](https://img.shields.io/badge/Power_BI-Star_Schema_BI-F2C811?logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Hybrid_AI_UI-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](#license)

</div>

---

## TL;DR

**SnowShield** is an end-to-end Cloud Data Engineering, Business Intelligence, and Hybrid AI Analytics platform. It unifies **structured transactional metrics** (orders, revenue, delivery SLAs) with **unstructured customer review semantics** (768-dimensional embeddings) inside a single governed Snowflake Data Warehouse.

Raw S3 files flow through an **Airflow-orchestrated, dbt-tested ELT pipeline** into a **Galaxy Star Schema**. From there, the same read-only role feeds **Power BI executive dashboards** and a **Gemini-powered conversational assistant** that chains SQL ranking into semantic review search, in one question.

### At a glance

| | | | |
|:---:|:---:|:---:|:---:|
| **7** GZIP CSV feeds ingested | **8** orchestrated daily tasks | **2** automated quality gates (WAP) | **768-dim** native Snowflake vectors |
| **4** conformed dimensions | **3** fact tables | **4** KPI marts | **3** Power BI dashboard pages |
| **95%** faster bulk vector ingestion | **1** read-only role for BI + AI | **SCD2** restaurant history | **0** external vector databases |

---

## Table of Contents

- [Skills Demonstrated](#skills-demonstrated)
- [Why SnowShield?](#why-snowshield)
- [System Architecture](#system-architecture)
- [Core Engineering Highlights](#core-engineering-highlights)
- [Key Design Decisions](#key-design-decisions)
- [Tech Stack](#tech-stack)
- [Data Model](#data-model)
- [Orchestration (Airflow)](#orchestration-airflow)
- [Hybrid Agentic AI Assistant](#hybrid-agentic-ai-assistant)
- [Executive BI Layer (Power BI)](#executive-bi-layer-power-bi)
- [Security & Governance](#security--governance)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Quickstart](#quickstart)
- [Configuration](#configuration)
- [Example Questions](#example-questions)
- [Screenshots](#screenshots)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Author](#author)
- [License](#license)

---

## Skills Demonstrated

| Area | What this project shows |
|---|---|
| **Data Engineering** | S3 → Snowflake ingestion with idempotent `COPY INTO`, layered `RAW → STAGING → SNAPSHOTS → MARTS` architecture, incremental loading |
| **Analytics Engineering** | dbt Core models, incremental facts, SCD Type 2 snapshots, data tests, Write-Audit-Publish quality gates |
| **Data Modeling** | Galaxy (multi-fact) star schema with conformed dimensions, explicit grain definitions, pre-aggregated KPI marts |
| **Orchestration & DevOps** | Dockerized Airflow (`LocalExecutor` + PostgreSQL), isolated dependency environments, retry-safe idempotent tasks |
| **Business Intelligence** | Power BI semantic model on a star schema with single-direction `*:1` relationships and executive KPI dashboards |
| **Applied AI / LLM Engineering** | Gemini function calling, Text-to-SQL, entity-chained RAG, native vector search, multi-model failover |
| **Security & Governance** | Least-privilege RBAC, SQL guardrails, row caps, secrets hygiene |
| **Performance Engineering** | Anti-join delta detection and bulk `UNION ALL` inserts for a 95% faster vector load |

---

## Why SnowShield?

Most analytics stacks split the story in two: dashboards answer *what* happened, while customer feedback sits in a separate system, so *why* it happened stays a guess. SnowShield closes that gap:

- **One governed warehouse** holds orders, deliveries, restaurants, users, and 768-dimensional review embeddings.
- **One read-only security role (`APP_BI_READER_ROLE`)** serves both **Power BI** executive dashboards and the **Streamlit** conversational AI assistant.
- **One query can combine both worlds:** rank restaurants by a metric with SQL, then retrieve *why* customers feel the way they do for **those exact restaurants**.

---

## System Architecture

```mermaid
flowchart LR
    S3["AWS S3<br/>7 GZIP CSV Feeds"] -->|Idempotent COPY INTO| RAW["Snowflake RAW<br/>7 Landing Tables"]
    RAW -->|dbt Staging Views| STG["STAGING Schema<br/>WAP Quality Gate"]
    STG -->|dbt Snapshot| SCD2["SNAPSHOTS Schema<br/>SCD Type 2 History"]
    SCD2 -->|dbt Marts| MARTS["MARTS Schema<br/>Galaxy Schema and KPI Marts"]
    MARTS -->|Anti-Join Batch Sync| VEC["MARTS.REVIEW_EMBEDDINGS<br/>VECTOR FLOAT 768"]
    MARTS <-->|Read-Only RBAC| PBI["Power BI<br/>Executive Dashboards"]
    MARTS <-->|Read-Only RBAC| AGENT["Gemini Function-Calling Agent<br/>Text-to-SQL and Entity-Chained RAG"]
    VEC <--> AGENT
```

**Data flow in brief**

1. Seven GZIP-compressed CSV feeds (`orders`, `order_items`, `reviews`, `users`, `restaurant`, `menu`, `food`) land in **AWS S3**.
2. An idempotent `COPY INTO` loads them into the Snowflake **RAW** schema via `@SNOWSHIELD_RAW_STAGE`.
3. **dbt staging views** type-cast and deduplicate the data, gated by `dbt test --select staging` (Write-Audit-Publish).
4. **dbt snapshots** capture SCD Type 2 history for restaurant attributes.
5. **dbt marts** publish the Galaxy Star Schema and pre-aggregated KPI marts, validated by `dbt test --select marts`.
6. A delta-detecting batch job (`enrich_reviews.py`) embeds new written reviews into `MARTS.REVIEW_EMBEDDINGS`.
7. **Power BI** and the **Streamlit Gemini Agent** consume the governed marts through `APP_BI_READER_ROLE`.

---

## Core Engineering Highlights

| Capability | Engineering Implementation |
|---|---|
| **Zero-ETL Native Vector Search** | Stores 768-dimensional review embeddings (`VECTOR(FLOAT, 768)`) directly inside `MARTS.REVIEW_EMBEDDINGS`. Eliminates external vector DB sync lag and enables single-query hybrid filtering (`WHERE UPPER(RESTAURANT_NAME) IN (...)` + `VECTOR_COSINE_SIMILARITY`). |
| **Galaxy Star Schema & WAP Gates** | Implements Write-Audit-Publish (WAP): `dbt test` quality gates halt the pipeline if staging or mart integrity fails. Includes SCD Type 2 snapshots on restaurants, 4 conformed dimensions, 3 fact tables, and 4 pre-aggregated KPI marts. |
| **Dual Consumption Layer** | Serves both **Power BI** executive dashboards (star-schema semantic model) and a **Streamlit** conversational assistant through the same read-only role (`APP_BI_READER_ROLE`). |
| **Entity-Chained Hybrid Reasoning** | Gemini Native Function Calling runs quantitative SQL rankings first, extracts exact `RESTAURANT_NAME` entities from the result set, and passes them as filters into semantic vector retrieval. |
| **Defense-in-Depth AI Security** | Enforces read-only database permissions, regex SQL guardrails blocking DDL/DML, mandatory `LIMIT` caps, and single-pass self-healing of SQL compilation errors. |
| **95% Faster Bulk Vector Ingestion** | Replaced row-by-row inserts with `LEFT JOIN` anti-join delta detection and parameterized `SELECT ... UNION ALL` bulk inserts (100 rows per transaction). |
| **Isolated Docker Orchestration** | Automates all 8 ELT, quality-gate, snapshot, and vector-sync tasks daily in Apache Airflow (`LocalExecutor` + PostgreSQL) using an isolated `/opt/airflow/dbt_venv` environment. |

---

## Key Design Decisions

| Decision | Why |
|---|---|
| **Vectors live in Snowflake, not a separate vector DB** | One system to govern, secure, and back up. No sync lag, and structured filters and similarity search run in a single SQL statement. |
| **Write-Audit-Publish with `dbt test` gates** | Bad data halts the pipeline before it reaches marts, so dashboards and the AI assistant never read unvalidated data. |
| **Entity-chained retrieval (SQL first, then RAG)** | Passing exact `RESTAURANT_NAME` values from SQL results into the vector filter keeps semantic answers grounded in the right entities instead of loosely related reviews. |
| **Anti-join delta detection for embeddings** | Only reviews without an embedding are processed, which makes the job idempotent, retry-safe, and far cheaper than re-embedding everything. |
| **Isolated `dbt_venv` inside the Airflow image** | Prevents Python dependency conflicts between Airflow 2.10.2 and `dbt-snowflake` / `google-genai`. |
| **One read-only role for BI and AI** | A single least-privilege access path means consistent governance and a smaller attack surface. |
| **Multi-model failover with keyword fallback** | The assistant keeps working through `503/504/429` errors and timeouts instead of failing the user. |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Storage / Landing | AWS S3 (7 GZIP CSV feeds) |
| Data Warehouse | Snowflake (`RAW` → `STAGING` → `SNAPSHOTS` → `MARTS`) |
| Transformation | dbt Core (views, incremental models, SCD2 snapshots, data tests) |
| Orchestration | Apache Airflow 2.10.2, LocalExecutor, PostgreSQL 15, Docker Compose |
| Vector Search | Snowflake native `VECTOR(FLOAT, 768)` + `VECTOR_COSINE_SIMILARITY` |
| LLM / Agent | Google Gemini (`gemini-embedding-001` + Flash Function Calling + multi-model failover) |
| Business Intelligence | Power BI Desktop (DirectQuery / Import star-schema semantic model) |
| Application | Python 3.12+, Streamlit |

---

## Data Model

### Galaxy Star Schema & Vector Index

**Conformed dimensions**

| Table | Description |
|---|---|
| `DIM_DATE` | Calendar dimension shared across all facts (`YEAR_NUMBER`, `QUARTER_NAME`, `MONTH_NAME`, `IS_WEEKEND`) |
| `DIM_RESTAURANT` | Restaurant attributes with SCD Type 2 history (`RATING`, `AVG_COST_FOR_TWO`, `PRICE_TIER`, `EFFECTIVE_FROM`) |
| `DIM_FOOD` | Menu catalog (`DIET_TYPE`, `RESTAURANTS_OFFERING_COUNT`, `AVG_MENU_PRICE`) |
| `DIM_USERS` | Customer demographics (`AGE_GROUP`, `GENDER`, `OCCUPATION`, `MONTHLY_INCOME`, `FAMILY_SIZE`) |

**Fact tables & vector store**

| Table | Grain |
|---|---|
| `FCT_ORDERS` | One row per order (financials, discounts, GST, delivery time, status) |
| `FCT_ORDER_ITEMS` | One row per food item within an order |
| `FCT_REVIEWS` | One row per customer review (rating, sentiment category, raw comment) |
| `REVIEW_EMBEDDINGS` | 1:1 with written reviews in `FCT_REVIEWS` (metadata-enriched text + `VECTOR(FLOAT, 768)`) |

**Pre-aggregated KPI marts**

| Mart | Purpose |
|---|---|
| `MART_DAILY_CITY_REVENUE` | Daily grain revenue, orders, AOV, active customers, and cancellations by city |
| `MART_DELIVERY_SLA` | Daily delivery-time buckets (under 30m, 31–45m, over 45m) and SLA compliance % |
| `MART_RESTAURANT_PERFORMANCE` | Restaurant-level orders, revenue, delivery averages, and review ratings |
| `MART_REVIEW_INSIGHTS` | Positive/negative sentiment ratios and written comment counts per restaurant |

```mermaid
erDiagram
    DIM_DATE ||--o{ FCT_ORDERS : "ORDER_DATE"
    DIM_RESTAURANT ||--o{ FCT_ORDERS : "RESTAURANT_ID"
    DIM_USERS ||--o{ FCT_ORDERS : "USER_ID"
    FCT_ORDERS ||--|{ FCT_ORDER_ITEMS : "ORDER_ID"
    DIM_FOOD ||--o{ FCT_ORDER_ITEMS : "FOOD_ID"
    DIM_RESTAURANT ||--o{ FCT_ORDER_ITEMS : "RESTAURANT_ID"
    FCT_ORDERS ||--o| FCT_REVIEWS : "ORDER_ID"
    DIM_RESTAURANT ||--o{ FCT_REVIEWS : "RESTAURANT_ID"
    DIM_USERS ||--o{ FCT_REVIEWS : "USER_ID"
    FCT_REVIEWS ||--o| REVIEW_EMBEDDINGS : "REVIEW_ID"
```

### Snowflake Schemas

| Schema | Role |
|---|---|
| `RAW` | Immutable landing tables loaded from S3 via `COPY INTO` |
| `STAGING` | Type-cast, deduplicated dbt views behind the WAP quality gate |
| `SNAPSHOTS` | SCD Type 2 historical change tracking for restaurant attributes |
| `MARTS` | Published dimensions, facts, KPI marts, and native vector store |

---

## Orchestration (Airflow)

The `snowshield_elt_pipeline` DAG runs **daily at 02:00 UTC** and chains **8 tasks** with two automated data-quality gates:

```mermaid
flowchart LR
    T1["1. verify_snowflake<br/>Health Check"] --> T2["2. ingest_s3_to_raw<br/>7x COPY INTO"]
    T2 --> T3["3. dbt_run_staging<br/>WRITE Views"]
    T3 --> T4{"4. dbt_test_staging<br/>AUDIT Gate"}
    T4 -->|Pass| T5["5. dbt_snapshot<br/>SCD Type 2"]
    T4 -->|Fail| HALT["Pipeline Halts<br/>Marts Protected"]
    T5 --> T6["6. dbt_run_marts<br/>PUBLISH Galaxy Schema"]
    T6 --> T7{"7. dbt_test_marts<br/>Integrity Gate"}
    T7 -->|Pass| T8["8. sync_ai_vector_embeddings<br/>dbt_venv enrich_reviews.py"]
    T7 -->|Fail| HALT
```

- **Executor:** `LocalExecutor` backed by PostgreSQL 15.
- **Dependency isolation:** `dbt-snowflake` and `google-genai` run inside `/opt/airflow/dbt_venv`, preventing Python version conflicts with Airflow 2.10.2.
- **Idempotency:** Snowflake's 64-day `COPY INTO` load history, dbt incremental logic, and anti-join vector deduplication allow safe task retries without duplicate records.

---

## Hybrid Agentic AI Assistant

The Streamlit assistant (`ai/app.py`) uses **Gemini Native Function Calling** to answer quantitative, qualitative, and hybrid questions in a single multi-turn conversation.

### Hybrid entity-chained execution flow

```mermaid
sequenceDiagram
    participant U as User
    participant G as Gemini Agent
    participant S as SQL Agent
    participant R as RAG Agent
    participant SF as Snowflake

    U->>G: "Which lowest-rated restaurants have complaints, and why?"
    G->>S: Tool 1: query_snowflake_sql()
    S->>SF: Guarded SELECT via APP_BI_READER_ROLE
    SF-->>S: Bottom-rated restaurants with written comments
    S-->>G: Exact RESTAURANT_NAME list
    G->>R: Tool 2: search_customer_reviews(restaurant_names=[...])
    R->>SF: VECTOR_COSINE_SIMILARITY + WHERE RESTAURANT_NAME IN (...)
    SF-->>R: Grounded review texts + Review IDs
    R-->>G: Citation evidence
    G-->>U: Synthesized answer + expandable SQL & Review traces
```

### AI module & resilience architecture

```mermaid
flowchart TB
    APP["app.py<br/>Streamlit UI + st.session_state Memory<br/>Gemini Function-Calling Loop"]
    LLM["llm_helper.py<br/>Dynamic Model Discovery<br/>Failover on 503/504/429/Timeout"]
    SQL["sql_agent.py<br/>Grain-Aware Schema Context<br/>Regex Guardrail + Self-Heal Retry"]
    RAG["rag_agent.py<br/>Entity-Chained Vector Search<br/>ILIKE Keyword Fallback on 429"]
    ENR["enrich_reviews.py<br/>Offline/Airflow Batch Pipeline<br/>Metadata Chunking + UNION ALL Bulk Load"]

    APP --> LLM
    APP --> SQL
    APP --> RAG
    SQL --> LLM
    ENR -.->|Populates REVIEW_EMBEDDINGS| RAG
```

| Module | Responsibility |
|---|---|
| `ai/app.py` | Streamlit UI, multi-turn conversation memory (`st.session_state`), and Gemini tool-calling loop |
| `ai/sql_agent.py` | Grain-aware Text-to-SQL (`GROUP BY` rules on daily marts), regex DDL/DML blocking, and error self-healing |
| `ai/rag_agent.py` | Native Snowflake `VECTOR_COSINE_SIMILARITY` with entity filtering and automatic keyword fallback |
| `ai/llm_helper.py` | Runtime `client.models.list()` discovery and automatic multi-model failover |
| `ai/enrich_reviews.py` | Idempotent `LEFT JOIN` delta detection, rate-limit pacing, and `UNION ALL` bulk vector loading |

---

## Executive BI Layer (Power BI)

Power BI connects directly to `SNOWSHIELDRAG.MARTS` using `APP_BI_READER_ROLE`, leveraging single-direction many-to-one (`*:1`) star-schema relationships from conformed dimensions to fact tables:

| Dashboard Page | Business KPIs & Visuals | Primary Source |
|---|---|---|
| **Revenue & Order Growth** | Gross/Net Revenue, AOV, active customers, cancellation rates by city and month | `MART_DAILY_CITY_REVENUE`, `FCT_ORDERS` |
| **Logistics & Delivery SLA** | Under-30m fast deliveries, 31–45m on-time deliveries, over-45m SLA breaches, compliance % | `MART_DELIVERY_SLA` |
| **Restaurant & Sentiment Scorecard** | Delivery time vs. rating correlation, positive/negative review ratios, top/bottom performers | `MART_RESTAURANT_PERFORMANCE`, `MART_REVIEW_INSIGHTS` |

---

## Security & Governance

- **Least privilege:** Both Power BI and the AI assistant connect exclusively via `APP_BI_READER_ROLE` (read-only `SELECT` access on `SNOWSHIELDRAG.MARTS`).
- **SQL guardrails:** Regex validation rejects DDL/DML (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `MERGE`, `TRUNCATE`).
- **Row caps:** A mandatory `LIMIT 50` is appended if omitted by the model.
- **Self-healing:** Snowflake SQL compilation errors are fed back to Gemini for a single-pass automatic repair.
- **Secrets management:** All credentials live in `.env` files excluded by `.gitignore` (`.env.example` provides the template).

---

## Project Structure

```text
├── airflow/
│   ├── dags/snowshield_elt_pipeline.py     # 8-task daily ELT + AI sync DAG
│   ├── Dockerfile                          # Airflow 2.10.2 + isolated dbt_venv
│   └── docker-compose.yml                  # LocalExecutor + PostgreSQL 15 stack
├── dbt_snowshield/
│   ├── models/staging/                     # Type-cast & deduplicated views
│   ├── models/marts/                       # Galaxy dims, incremental facts & KPI marts
│   ├── snapshots/                          # SCD Type 2 restaurant history
│   └── dbt_project.yml
├── ai/
│   ├── app.py                              # Streamlit UI + multi-turn memory + tool loop
│   ├── sql_agent.py                        # Grain-aware Text-to-SQL + regex guardrails
│   ├── rag_agent.py                        # Entity-chained cosine similarity + keyword fallback
│   ├── llm_helper.py                       # Dynamic model discovery + multi-model failover
│   └── enrich_reviews.py                   # Idempotent batch embedding & UNION ALL loader
├── bi/
│   └── snowshield_executive_dashboard.pbix # Power BI star-schema report
├── docs/screenshots/                       # Airflow, Snowflake, Power BI & Streamlit captures
├── .env.example                            # Environment variable template
├── .gitignore                              # Excludes .env, profiles.yml, target/, logs/, .venv/
├── requirements.txt                        # Python dependencies for Streamlit AI app
└── README.md
```

---

## Prerequisites

- Docker Desktop with Docker Compose v2
- Python 3.12+
- A Snowflake account with warehouse `COMPUTE_WH`, database `SNOWSHIELDRAG`, external stage `@SNOWSHIELD_RAW_STAGE`, and read-only role `APP_BI_READER_ROLE`
- An AWS S3 bucket containing the 7 GZIP CSV feeds linked via Snowflake Storage Integration
- A Google Gemini API key (`GEMINI_API_KEY`)
- Power BI Desktop (Windows) for the executive BI layer

---

## Quickstart

### 1. Configure the environment

```bash
cp .env.example .env
cp .env.example airflow/.env
# Populate SNOWFLAKE_* credentials and GEMINI_API_KEY in both files
```

### 2. Start Apache Airflow and run the ELT + vector pipeline

```bash
cd airflow
docker compose up -d --build
```

Open <http://localhost:8080> (default: `admin` / `admin`), unpause `snowshield_elt_pipeline`, and click **Trigger DAG**.

### 3. Launch the Hybrid AI Assistant

```bash
cd ..
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run ai/app.py
```

Open <http://localhost:8501> in your browser.

### 4. Connect Power BI Desktop

1. Open **Power BI Desktop** → **Get Data** → **Snowflake**.
2. Enter `<SNOWFLAKE_ACCOUNT>.snowflakecomputing.com` and warehouse `COMPUTE_WH` (Role: `APP_BI_READER_ROLE`).
3. Select the `DIM_*`, `FCT_*`, and `MART_*` tables from `SNOWSHIELDRAG.MARTS` and load.

---

## Configuration

| Variable | Description |
|---|---|
| `SNOWFLAKE_ACCOUNT` | Snowflake account identifier |
| `SNOWFLAKE_USER` / `SNOWFLAKE_PASSWORD` | Snowflake service credentials |
| `SNOWFLAKE_ROLE` | ETL role for Airflow (`ACCOUNTADMIN`); AI & BI enforce `APP_BI_READER_ROLE` |
| `SNOWFLAKE_WAREHOUSE` | Compute warehouse (e.g., `COMPUTE_WH`) |
| `SNOWFLAKE_DATABASE` | Target database (`SNOWSHIELDRAG`) |
| `GEMINI_API_KEY` | Google Gemini API key |

> **Never commit `.env` files.** Verify `.env`, `airflow/.env`, and `profiles.yml` are listed in `.gitignore` before pushing.

---

## Example Questions

| Question | Path |
|---|---|
| *"What are the top 5 cities by total order revenue and average order value?"* | SQL |
| *"Which of those 5 cities has the highest delivery SLA compliance?"* | Multi-turn follow-up |
| *"Which restaurants have the lowest customer ratings and what are customers complaining about?"* | Entity-chained SQL → Vector RAG |

---

## Screenshots

### Apache Airflow 8-Task DAG (`snowshield_elt_pipeline`)
![Airflow DAG](docs/screenshots/airflow_dag.png)

### Snowflake `MARTS` Galaxy Schema & `REVIEW_EMBEDDINGS`
![Snowflake Marts and Vectors](docs/screenshots/snowflake_marts.png)

### Streamlit Hybrid AI Assistant
![Streamlit Hybrid AI](docs/screenshots/streamlit_chat.png)

### Power BI Executive Dashboard
![Power BI Dashboard](docs/screenshots/powerbi_dashboard.png)

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Airflow UI not reachable on `:8080` | Run `docker compose ps` and check `docker compose logs airflow-webserver` |
| `google-genai` or `dbt` not found in Airflow task | Verify the DAG invokes binaries from `/opt/airflow/dbt_venv/bin/` |
| `429 RESOURCE_EXHAUSTED` during vector sync | `enrich_reviews.py` gracefully saves committed batches and resumes on the next daily run |
| `ReadTimeout` on multi-step AI queries | `app.py` uses a 90s timeout and fails over automatically across Flash models via `llm_helper.py` |
| Assistant returns no review evidence | Confirm `sync_ai_vector_embeddings` has populated `MARTS.REVIEW_EMBEDDINGS` |
| Power BI cannot see tables | Confirm the role is `APP_BI_READER_ROLE` and the schema is `MARTS` |

---

## Roadmap

- [ ] Migrate exact vector scans to **Snowflake Cortex Search** for ANN scaling at 10M+ reviews
- [ ] Upgrade regex SQL guardrails to deterministic AST parsing with `sqlglot`
- [ ] Add GitHub Actions CI for `dbt test` and automated RAGAS evaluation on pull requests
- [ ] Scale Airflow from `LocalExecutor` to `KubernetesExecutor` / AWS MWAA with AWS Secrets Manager

---

## Author

**Shivam Mewada**, B.Tech Computer Science & Engineering (2026), LNCTE Bhopal.

Built as an end-to-end showcase of modern data engineering, analytics engineering, BI, and applied AI on the Snowflake Data Cloud. Open to Data Engineering and Data Analytics roles.

- LinkedIn: [https://www.linkedin.com/in/shivam-mewada-01b92b291/]


---

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.

<div align="center">

⭐ If you found this project useful, consider giving it a star.

</div>