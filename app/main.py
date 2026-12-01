"""RepoScope chat interface; cloud access uses ADC, never uploaded keys."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from html import escape
from agent.analyst import ask

st.set_page_config(page_title="RepoScope AI", page_icon="??", layout="wide")
st.title("RepoScope AI")
st.caption("Ask about pandas, Polars and Dask using verified warehouse results.")
st.info("Coverage: observed issues from recent-update collections. Counts are not complete repository backlogs. Snapshot history starts when observation began.")
if "messages" not in st.session_state:
    st.session_state.messages = []
if st.button("Clear conversation"):
    st.session_state.messages = []
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        for evidence in message.get("evidence", []):
            with st.expander(evidence["view"]):
                rows = evidence["rows"]
                if rows:
                    headers = list(rows[0])
                    table = "<table style='border-collapse:collapse;width:100%'><thead><tr>" + "".join("<th style='text-align:left;padding:8px;border-bottom:1px solid #bbb'>" + escape(key) + "</th>" for key in headers) + "</tr></thead><tbody>"
                    for row in rows:
                        table += "<tr>" + "".join("<td style='padding:8px;border-bottom:1px solid #ddd'>" + escape(str(row.get(key, ""))) + "</td>" for key in headers) + "</tr>"
                    st.html(table + "</tbody></table>")
                else:
                    st.caption("No rows returned within this tool's coverage.")
                st.caption("Source refresh: " + "; ".join(str(row["repository"]) + " = " + str(row["last_collected_at"]) for row in evidence["data_refreshed"]))
                st.caption(f"Query job: {evidence['query_job_id']} ? limit {evidence['row_limit']}")
question = st.chat_input("Compare median closure times, show observed changes, or inspect weekly activity")
if question:
    with st.chat_message("user"):
        st.markdown(question)
    try:
        with st.spinner("Checking warehouse evidence?"):
            result = ask(question, history=st.session_state.messages)
        st.session_state.messages.extend([{"role": "user", "content": question}, {"role": "assistant", "content": result["answer"], "evidence": result["evidence"]}])
        st.rerun()
    except Exception as exc:
        st.error(f"Request failed ({type(exc).__name__}). Check GCP credentials, model availability and permissions, or narrow the question.")
