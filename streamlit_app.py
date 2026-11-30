"""Streamlit interface.  Run with:  streamlit run streamlit_app.py"""
import json

import streamlit as st

from agent import AgentError, generate_report, to_markdown
from agent.config import demo_mode

st.set_page_config(page_title="Company Intelligence Agent", page_icon="🔎")
st.title("🔎 AI Company Intelligence Agent")
st.caption("Researches a company on the web and drafts a report. Check facts before using them.")
if demo_mode():
    st.warning("Demo mode is on: results are fictional sample data.")

with st.form("request"):
    company = st.text_input("Company name", max_chars=100)
    website = st.text_input("Company website (optional)", max_chars=200)
    offering = st.text_area("What do you offer? (optional, used in the pitch)", max_chars=600)
    submitted = st.form_submit_button("Generate report", type="primary")

if submitted:
    st.session_state.pop("result", None)
    try:
        with st.status("Working... this can take a few minutes", expanded=True) as status:
            st.session_state["result"] = generate_report(
                company, website, offering, progress=lambda message: st.text(message))
            status.update(label="Report ready", state="complete", expanded=False)
    except AgentError as exc:
        status = locals().get("status")
        if status:
            status.update(label="Failed", state="error")
        st.error(str(exc))

# Kept in session state so the report survives download button reruns.
if "result" in st.session_state:
    result = st.session_state["result"]
    markdown = to_markdown(result)
    st.markdown(markdown)
    usage = result["usage"]
    st.caption(f"Searches: {usage['searches']} | Tokens in: {usage['input_tokens']} | "
               f"out: {usage['output_tokens']}")
    left, right = st.columns(2)
    left.download_button("Download Markdown", markdown, "report.md", "text/markdown")
    right.download_button("Download JSON", json.dumps(result, indent=2), "report.json",
                          "application/json")
