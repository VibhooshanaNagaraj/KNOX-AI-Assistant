"""AI Chat page with persistent SQLite sessions and grounded citations."""

import uuid
import streamlit as st

from core.rag_pipeline import RAGPipeline
from database.db_manager import DBManager


def render_chat(db: DBManager, rag_pipeline: RAGPipeline) -> None:
    """Render the AI Chat interface with session management."""
    st.markdown('<div class="knox-header">AI Intelligence Chat</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Ask multi-document questions with hybrid retrieval and verifiable page citations.</div>',
        unsafe_allow_html=True,
    )

    sessions = db.list_sessions()
    if "active_session_id" not in st.session_state:
        if sessions:
            st.session_state.active_session_id = sessions[0]["id"]
        else:
            new_id = str(uuid.uuid4())[:8]
            db.create_session(new_id, "Session 1")
            st.session_state.active_session_id = new_id
            sessions = db.list_sessions()

    col_sess, col_new, col_clear = st.columns([3, 1, 1])
    with col_sess:
        session_map = {s["id"]: f"{s['title']} ({s['id']})" for s in sessions}
        selected_id = st.selectbox(
            "Conversation Session",
            options=list(session_map.keys()),
            format_func=lambda x: session_map[x],
            index=list(session_map.keys()).index(st.session_state.active_session_id)
            if st.session_state.active_session_id in session_map
            else 0,
            label_visibility="collapsed",
        )
        st.session_state.active_session_id = selected_id
    with col_new:
        if st.button("New Session", use_container_width=True):
            new_id = str(uuid.uuid4())[:8]
            db.create_session(new_id, f"Session {len(sessions) + 1}")
            st.session_state.active_session_id = new_id
            st.rerun()
    with col_clear:
        if st.button("Delete Session", use_container_width=True):
            db.delete_session(st.session_state.active_session_id)
            st.session_state.pop("active_session_id", None)
            st.rerun()

    docs = db.list_documents()
    doc_options = {d["id"]: d["filename"] for d in docs if d["status"] == "indexed"}
    selected_docs = st.multiselect(
        "Filter by Documents (leave empty to search all)",
        options=list(doc_options.keys()),
        format_func=lambda x: doc_options[x],
    )

    messages = db.get_messages(st.session_state.active_session_id)
    for msg in messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("citations"):
                with st.expander("Sources & Evidence"):
                    for c in msg["citations"]:
                        st.markdown(
                            f"- **{c['filename']}** (Page {c['page_number']}) — "
                            f"`{c.get('retrieval_mode', 'hybrid')}` | Score: `{c.get('score', 0)}`\n"
                            f"  > {c.get('excerpt', '')}"
                        )

    if prompt := st.chat_input("Ask a question across your indexed documents..."):
        db.add_message(st.session_state.active_session_id, "user", prompt)
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Retrieving evidence and generating grounded response..."):
                try:
                    result = rag_pipeline.answer_question(
                        question=prompt,
                        doc_ids=selected_docs or None,
                        chat_history=messages,
                    )
                    answer = result["answer"]
                    citations = result["citations"]
                except Exception as exc:
                    answer = f"Error generating response: {exc}"
                    citations = []

                st.markdown(answer)
                if citations:
                    with st.expander("Sources & Evidence"):
                        for c in citations:
                            st.markdown(
                                f"- **{c['filename']}** (Page {c['page_number']}) — "
                                f"`{c.get('retrieval_mode', 'hybrid')}` | Score: `{c.get('score', 0)}`\n"
                                f"  > {c.get('excerpt', '')}"
                            )
                db.add_message(st.session_state.active_session_id, "assistant", answer, citations)

