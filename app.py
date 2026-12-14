"""Streamlit entry point for the AI-powered data analysis assistant."""

from __future__ import annotations

import hashlib
import os
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from data_agent.agent import AgentError, answer_question
from data_agent.analysis import describe, missing_values, overview
from data_agent.ingestion import DatasetError, load_dataset
from data_agent.persistence import initialize_database, save_message
from data_agent.visualization import render_chart

load_dotenv()
DB_PATH = Path("data") / "chat_history.db"


def main() -> None:
    st.set_page_config(page_title="Data Analysis Agent", page_icon="📊", layout="wide")
    st.title("📊 AI-Powered Data Analysis Agent")
    st.caption("Upload a dataset, then ask questions in plain language. Your file is analyzed in memory.")

    uploaded = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])
    if uploaded is None:
        st.info("Upload a CSV or Excel file to begin.")
        return
    try:
        frame = load_dataset(uploaded.name, uploaded.getvalue())
    except DatasetError as exc:
        st.error(str(exc))
        return

    digest = hashlib.sha256(uploaded.getvalue()).hexdigest()
    if st.session_state.get("dataset_digest") != digest:
        st.session_state.dataset_digest = digest
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.history = []
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("session_id", str(uuid.uuid4()))

    with st.sidebar:
        st.subheader("Dataset")
        st.write(f"**{len(frame):,} rows · {len(frame.columns)} columns**")
        st.caption("File: " + uploaded.name)
        st.markdown("**Columns and types**")
        st.dataframe(overview(frame)["data_types"], use_container_width=True)
        if st.button("Clear conversation"):
            st.session_state.history = []
            st.rerun()
        if not os.getenv("OPENAI_API_KEY"):
            st.warning("Set OPENAI_API_KEY in .env to enable AI chat.")

    preview, summary, missing = st.tabs(["Preview", "Summary", "Missing values"])
    with preview:
        st.dataframe(frame.head(100), use_container_width=True)
    with summary:
        st.json(describe(frame))
    with missing:
        st.json(missing_values(frame))

    st.subheader("Ask about your data")
    for item in st.session_state.history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
            if item.get("charts"):
                for spec in item["charts"]:
                    st.pyplot(render_chart(spec), clear_figure=True)

    question = st.chat_input("For example: Which department has the highest average salary?")
    if question:
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Analyzing the dataset…"):
                    result = answer_question(question, frame, st.session_state.history[:-1])
                answer = result["answer"]
                st.markdown(answer)
                for spec in result.get("charts", []):
                    st.pyplot(render_chart(spec), clear_figure=True)
                    if spec.get("sampled"):
                        st.caption("Chart uses up to 5,000 non-missing rows.")
                st.session_state.history.append({"role": "assistant", "content": answer, "charts": result.get("charts", [])})
                persist_turn(st.session_state.session_id, question, answer)
            except (AgentError, ValueError) as exc:
                st.error(str(exc))
                st.session_state.history.pop()


def persist_turn(session_id: str, question: str, answer: str) -> None:
    """Persist only conversational text; uploaded dataset values are not stored."""
    try:
        initialize_database(DB_PATH)
        save_message(DB_PATH, session_id, "user", question)
        save_message(DB_PATH, session_id, "assistant", answer)
    except OSError as exc:
        st.warning(f"Could not save chat history: {exc}")


if __name__ == "__main__":
    main()
