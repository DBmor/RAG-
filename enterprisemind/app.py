"""Streamlit UI.   Run:  streamlit run app.py"""
from pathlib import Path

import streamlit as st

import config
from ingestion.indexer import ingest_folder, ingest_pdf
from memory.chat_memory import new_history
from pipeline import EnterpriseMind
from retrieval.sql_store import list_people
from retrieval.vector_store import get_vectorstore

st.set_page_config(page_title="EnterpriseMind AI", page_icon="🧠", layout="wide")
BADGE = {"HIGH": "🟢 HIGH", "MEDIUM": "🟡 MEDIUM", "LOW": "🔴 LOW"}


@st.cache_resource
def load_engine():
    vs = get_vectorstore()
    return vs, EnterpriseMind(vs)


@st.cache_data(ttl=300)
def people(role: str):
    return list_people(role)


vs, engine = load_engine()

# ------------------------------------------------------------- sidebar: demo login + uploads
with st.sidebar:
    st.title("🧠 EnterpriseMind AI")
    role = st.radio("Login as", ["customer", "employee"], horizontal=True)
    try:
        plist = people(role)
    except Exception as e:
        st.error(f"PostgreSQL not reachable: {e}")
        st.stop()
    user = st.selectbox("User", plist, format_func=lambda p: f"{p['id']} - {p['name']}")
    user_id = user["id"]

    # new user/role = new conversation (memory is per session)
    session_key = f"{role}:{user_id}"
    if st.session_state.get("session_key") != session_key:
        st.session_state.session_key = session_key
        st.session_state.messages = []
        st.session_state.history = new_history()

    st.caption(f"Chunks in ChromaDB: {vs._collection.count()}")
    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.session_state.history = new_history()
        st.rerun()

    if role == "employee":
        st.divider()
        st.subheader("Upload documents")
        files = st.file_uploader("PDF files", type="pdf", accept_multiple_files=True)
        department = st.selectbox("Department", ["HR", "Customer Support", "Compliance", "Operations", "General"])
        classification = st.selectbox("Access", ["Internal", "Public"],
                                      help="Public = customers can see it. Internal = employees only.")
        if st.button("Index uploaded files") and files:
            target = Path(config.DOCS_DIR) / "Uploaded"
            target.mkdir(parents=True, exist_ok=True)
            for f in files:
                path = target / f.name
                path.write_bytes(f.getbuffer())
                with st.spinner(f"Indexing {f.name}..."):
                    n = ingest_pdf(vs, path, department, classification)
                st.success(f"{f.name}: {n} chunks")
        if st.button("Index documents/ folder"):
            with st.spinner("Indexing..."):
                report = ingest_folder(vs)
            st.success(f"Indexed {len(report)} files")


# ------------------------------------------------------------- chat
def render_meta(m: dict):
    if m.get("confidence"):
        st.caption(f"Confidence: {BADGE[m['confidence']]} ({m['score']:.2f})")
        if m["confidence"] == "LOW":
            st.warning("Low confidence - please verify with HR / Customer Support.")
    if m.get("sources"):
        with st.expander(f"Sources ({len(m['sources'])})"):
            for s in m["sources"]:
                st.markdown(f"**[{s['n']}] {s['label']}**")
                st.caption(s["snippet"] + "...")
    if m.get("debug"):
        with st.expander("Pipeline details"):
            st.json(m["debug"])


st.header("Ask about company policies, orders, tickets or leave")
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            render_meta(msg)

if question := st.chat_input("Type your question..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                res = engine.ask(question, role, user_id, st.session_state.history)
            except Exception as e:
                st.error(f"Error: {e}")
                st.stop()
        st.markdown(res.answer)
        meta = {"confidence": res.confidence, "score": res.score, "sources": res.sources, "debug": res.debug}
        render_meta(meta)
    st.session_state.messages.append({"role": "assistant", "content": res.answer, **meta})
