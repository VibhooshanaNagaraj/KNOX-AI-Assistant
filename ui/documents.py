"""Document Library page: upload, index, re-index, and delete PDFs."""

from pathlib import Path
import streamlit as st

from config.settings import settings
from core.document_processor import DocumentProcessor
from core.text_chunker import TextChunker
from core.vector_store import VectorStore
from database.db_manager import DBManager


def _index_single_file(
    file_path: Path,
    processor: DocumentProcessor,
    chunker: TextChunker,
    vector_store: VectorStore,
    db: DBManager,
) -> None:
    """Process, chunk, embed, and record a PDF document."""
    doc_id = processor.compute_doc_id(file_path)
    db.upsert_document(
        doc_id=doc_id,
        filename=file_path.name,
        file_path=str(file_path),
        file_size=file_path.stat().st_size,
        status="processing",
    )
    try:
        processed = processor.process_pdf(file_path)
        chunks = chunker.chunk_document(processed)
        vector_store.delete_document(doc_id)
        vector_store.add_chunks(chunks)
        db.upsert_document(
            doc_id=doc_id,
            filename=processed.filename,
            file_path=processed.file_path,
            file_size=processed.file_size,
            page_count=processed.page_count,
            chunk_count=len(chunks),
            status="indexed",
            metadata=processed.metadata,
        )
    except Exception as exc:
        db.upsert_document(
            doc_id=doc_id,
            filename=file_path.name,
            file_path=str(file_path),
            file_size=file_path.stat().st_size if file_path.exists() else 0,
            status="error",
            error_message=str(exc),
        )
        raise


def render_documents(
    db: DBManager,
    processor: DocumentProcessor,
    chunker: TextChunker,
    vector_store: VectorStore,
) -> None:
    """Render the Document Library page."""
    st.markdown('<div class="knox-header">Document Library</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Upload, validate, index, and manage PDF documents in your knowledge base.</div>',
        unsafe_allow_html=True,
    )

    uploaded_files = st.file_uploader(
        "Upload PDF Documents",
        type=["pdf"],
        accept_multiple_files=True,
        help=f"Maximum file size: {settings.max_file_size_mb} MB per PDF.",
    )

    if uploaded_files and st.button("Process & Index Uploaded PDFs", use_container_width=True):
        progress = st.progress(0)
        for idx, uf in enumerate(uploaded_files, start=1):
            safe_name = Path(uf.name).name
            dest = (settings.upload_dir / safe_name).resolve()
            if not dest.is_relative_to(settings.upload_dir.resolve()):
                st.error(f"Invalid filename `{uf.name}`.")
                continue
            dest.write_bytes(uf.getbuffer())
            with st.spinner(f"Indexing {uf.name}..."):
                try:
                    _index_single_file(dest, processor, chunker, vector_store, db)
                    st.success(f"Indexed `{uf.name}` successfully.")
                except Exception as exc:
                    st.error(f"Failed to index `{uf.name}`: {exc}")
            progress.progress(idx / len(uploaded_files))

    st.markdown("### Indexed Documents")
    docs = db.list_documents()
    if not docs:
        st.info("No documents indexed yet. Upload PDFs above to get started.")
        return

    for doc in docs:
        size_kb = round(doc.get("file_size", 0) / 1024, 1)
        status = doc.get("status", "unknown")
        badge_cls = "knox-badge" if status == "indexed" else "knox-badge-blue"
        st.markdown(
            f"""
            <div class="knox-card">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <strong style="font-size:1.05rem;">{doc['filename']}</strong>
                        <div style="color:#94a3b8; font-size:0.85rem; margin-top:0.25rem;">
                            {doc.get('page_count', 0)} pages &bull; {doc.get('chunk_count', 0)} chunks &bull; {size_kb} KB
                        </div>
                    </div>
                    <span class="{badge_cls}">{status.upper()}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if doc.get("error_message"):
            st.error(doc["error_message"])

        c1, c2, _ = st.columns([1, 1, 4])
        with c1:
            if st.button("Re-index", key=f"reindex_{doc['id']}"):
                fpath = Path(doc["file_path"])
                if fpath.exists():
                    try:
                        _index_single_file(fpath, processor, chunker, vector_store, db)
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Re-index failed: {exc}")
                else:
                    st.error("Original file not found on disk.")
        with c2:
            if st.button("Delete", key=f"delete_{doc['id']}"):
                vector_store.delete_document(doc["id"])
                db.delete_document(doc["id"])
                fpath = Path(doc["file_path"])
                if fpath.exists():
                    fpath.unlink()
                st.rerun()

