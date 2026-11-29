import os
import streamlit as st
from google import genai
from google.genai import types
from dotenv import load_dotenv
from sql_agent import run_text_to_sql
from rag_agent import run_review_rag
from llm_helper import get_working_models

load_dotenv()

st.set_page_config(page_title="SnowShield AI Analytics", layout="wide")
st.title("SnowShield Hybrid AI Data Assistant")
st.caption("Agentic Tool-Calling | Snowflake MARTS + Native Vector Search + Gemini")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Session Controls")
    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.markdown("---")
    st.markdown("**Architecture Mode:** Agentic Tool Calling")
    st.markdown("**Warehouse:** `SNOWSHIELDRAG.MARTS`")
    st.markdown("**Vector Index:** `REVIEW_EMBEDDINGS (768d)`")

# Render existing conversation history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        for trace in msg.get("traces", []):
            if trace["type"] == "sql":
                with st.expander(f"SQL Tool Execution: {trace['question']}", expanded=False):
                    st.code(trace["sql"], language="sql")
                    st.dataframe(trace["dataframe"], use_container_width=True)
            elif trace["type"] == "rag":
                label = f"RAG Citations ({trace['search_mode']})"
                if trace.get("entity_filter"):
                    label += f" — Filtered to {len(trace['entity_filter'])} SQL entities"
                with st.expander(label, expanded=False):
                    if not trace["sources"]:
                        st.info("No matching review comments found in the embedded subset for these exact filters.")
                    for src in trace["sources"]:
                        st.markdown(
                            f"**[{src['review_id']}]** {src['restaurant']} ({src['city']}) — "
                            f"Rating: {src['rating']}/5 | Score: `{src['similarity']}`\n\n> {src['text']}"
                        )


def run_agentic_turn(user_question: str, history: list[dict]) -> tuple[str, list[dict]]:
    traces = []

    # Define Python tools exposed to Gemini Function Calling
    def query_snowflake_sql(analytical_question: str) -> str:
        """Executes a read-only Snowflake SQL query against SNOWSHIELDRAG.MARTS for metrics, revenue, counts, rankings, or restaurant lists."""
        res = run_text_to_sql(analytical_question)
        traces.append({
            "type": "sql",
            "question": analytical_question,
            "sql": res["sql"],
            "dataframe": res["dataframe"],
        })
        return f"Executed SQL:\n{res['sql']}\n\nResults:\n{res['markdown_table']}"

    def search_customer_reviews(
        topic_query: str,
        restaurant_names: list[str] | None = None,
        city: str | None = None,
    ) -> str:
        """Searches customer review feedback in Snowflake MARTS.REVIEW_EMBEDDINGS. Optionally filter by exact restaurant_names or city obtained from SQL results."""
        res = run_review_rag(
            question=topic_query,
            restaurant_names=restaurant_names,
            city=city,
        )
        traces.append({
            "type": "rag",
            "search_mode": res["search_mode"],
            "entity_filter": res["entity_filter"],
            "sources": res["sources"],
        })
        if not res["sources"]:
            return "No matching review comments found in MARTS.REVIEW_EMBEDDINGS for those exact filters."
        formatted = "\n".join(
            [f"[Review ID: {s['review_id']}] {s['text']}" for s in res["sources"]]
        )
        return f"Retrieval Mode: {res['search_mode']}\nRetrieved Reviews:\n{formatted}"

    # Build recent multi-turn context (last 6 messages)
    recent_turns = "\n".join(
        [f"{m['role'].upper()}: {m['content']}" for m in history[-6:]]
    )

    system_instruction = """
    You are SnowShield AI, an expert Data & Customer Experience Analyst connected to Snowflake.
    You have two tools:
    1. `query_snowflake_sql`: For quantitative KPIs, rankings, revenues, SLA metrics, and finding specific restaurants or cities.
    2. `search_customer_reviews`: For qualitative customer complaints, praise, and review text.

    CRITICAL MULTI-STEP WORKFLOW:
    - If the user asks BOTH for metrics/rankings AND why customers feel that way (e.g., "Which restaurants have the lowest ratings and what are customers complaining about?"), ALWAYS call `query_snowflake_sql` FIRST.
    - When querying lowest/highest rated restaurants for review analysis, ask `query_snowflake_sql` to filter `WHERE WRITTEN_COMMENTS_COUNT > 0` in `MART_REVIEW_INSIGHTS` so the restaurants actually have written reviews.
    - Then extract the exact `RESTAURANT_NAME` values returned by SQL and pass them into `search_customer_reviews(topic_query=..., restaurant_names=[...])` so the reviews match those exact restaurants!
    - Always cite specific `[Review ID: ...]` numbers when referencing customer feedback.
    """

    full_prompt = f"Recent Conversation:\n{recent_turns}\n\nCurrent User Question: {user_question}"

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY"),
        http_options=types.HttpOptions(
            timeout=90000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )

    models = get_working_models(client)
    last_err = None

    for model_name in models:
        try:
            traces.clear()
            response = client.models.generate_content(
                model=model_name,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    tools=[query_snowflake_sql, search_customer_reviews],
                ),
            )
            return response.text, traces
        except Exception as err:
            last_err = err
            err_msg = f"{type(err).__name__}: {err}"
            if any(c in err_msg for c in ("503", "504", "429", "404", "UNAVAILABLE", "DEADLINE_EXCEEDED", "ReadTimeout", "timed out")):
                continue
            raise err

    raise last_err

question = st.chat_input("Ask follow-up questions about revenue, SLA, or specific restaurant reviews...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Agent reasoning & calling Snowflake tools..."):
            answer_text, tool_traces = run_agentic_turn(question, st.session_state.messages[:-1])

        st.markdown(answer_text)
        for trace in tool_traces:
            if trace["type"] == "sql":
                with st.expander(f"SQL Tool Execution: {trace['question']}", expanded=True):
                    st.code(trace["sql"], language="sql")
                    st.dataframe(trace["dataframe"], use_container_width=True)
            elif trace["type"] == "rag":
                label = f"RAG Citations ({trace['search_mode']})"
                if trace.get("entity_filter"):
                    label += f" — Filtered to {len(trace['entity_filter'])} SQL entities"
                with st.expander(label, expanded=True):
                    if not trace["sources"]:
                        st.info("No matching review comments found in the embedded subset for these exact filters.")
                    for src in trace["sources"]:
                        st.markdown(
                            f"**[{src['review_id']}]** {src['restaurant']} ({src['city']}) — "
                            f"Rating: {src['rating']}/5 | Score: `{src['similarity']}`\n\n> {src['text']}"
                        )

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer_text,
        "traces": tool_traces,
    })