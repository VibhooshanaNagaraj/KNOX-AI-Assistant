"""FastAPI Cloud Backend for KNOX AI (wraps existing core & service modules)."""

import os
import tempfile
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config.settings import settings
from core.document_processor import DocumentProcessor
from core.embedding_service import EmbeddingService
from core.llm_service import LLMService
from core.rag_pipeline import RAGPipeline
from core.retrieval_service import RetrievalService
from core.text_chunker import TextChunker
from core.vector_store import VectorStore
from database.db_manager import DBManager
from services.analysis_service import AnalysisService
from services.comparison_service import ComparisonService
from services.conflict_detection import ConflictDetectionService
from services.knowledge_graph import KnowledgeGraphService

app = FastAPI(title="KNOX AI Cloud Backend", version="1.0.0")


def verify_api_key(x_knox_api_key: Optional[str] = Header(default=None)):
    expected = os.getenv("KNOX_API_KEY", "").strip()
    if expected and x_knox_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-KNOX-API-KEY.")

allowed_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = DBManager(settings.sqlite_db_path)
processor = DocumentProcessor(max_file_size_mb=settings.max_file_size_mb)
chunker = TextChunker(chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap)
embedding_service = EmbeddingService(model=settings.embedding_model, base_url=settings.ollama_base_url)
llm_service = LLMService(
    model=settings.llm_model,
    base_url=settings.ollama_base_url,
    temperature=settings.llm_temperature,
    num_predict=settings.llm_max_tokens,
)
vector_store = VectorStore(
    persist_dir=settings.chroma_db_dir,
    embedding_service=embedding_service,
    collection_name=settings.collection_name,
)
retrieval_service = RetrievalService(vector_store=vector_store)
rag_pipeline = RAGPipeline(retrieval_service=retrieval_service, llm_service=llm_service)
comparison_service = ComparisonService(vector_store=vector_store, llm_service=llm_service)
conflict_service = ConflictDetectionService(vector_store=vector_store, llm_service=llm_service)
kg_service = KnowledgeGraphService(vector_store=vector_store, llm_service=llm_service)
analysis_service = AnalysisService(vector_store=vector_store, llm_service=llm_service)


class ChatRequest(BaseModel):
    question: str
    doc_ids: Optional[List[str]] = None
    top_k: int = 5


class DocIdsRequest(BaseModel):
    doc_ids: List[str]
    topic: str = ""


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ollama": llm_service.check_status(),
        "documents": len(db.list_documents()),
        "vector_chunks": vector_store.count(),
    }


@app.get("/documents", dependencies=[Depends(verify_api_key)])
def list_documents():
    return {"documents": db.list_documents()}


@app.post("/documents/upload", dependencies=[Depends(verify_api_key)])
async def upload_document(file: UploadFile = File(...)):
    safe_name = Path(file.filename or "upload.pdf").name
    dest = (settings.upload_dir / safe_name).resolve()
    if not dest.is_relative_to(settings.upload_dir.resolve()):
        raise HTTPException(status_code=400, detail="Invalid filename.")
    content = await file.read()
    dest.write_bytes(content)

    doc_id = processor.compute_doc_id(dest)
    try:
        parsed = processor.process_pdf(dest)
        chunks = chunker.chunk_document(parsed)
        vector_store.delete_document(doc_id)
        vector_store.add_chunks(chunks)
        db.upsert_document(
            doc_id=doc_id,
            filename=parsed.filename,
            file_path=parsed.file_path,
            file_size=parsed.file_size,
            page_count=parsed.page_count,
            chunk_count=len(chunks),
            status="indexed",
            metadata=parsed.metadata,
        )
        return {"doc_id": doc_id, "filename": parsed.filename, "pages": parsed.page_count, "chunks": len(chunks)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/chat", dependencies=[Depends(verify_api_key)])
def chat(req: ChatRequest):
    return rag_pipeline.answer_question(question=req.question, doc_ids=req.doc_ids, top_k=req.top_k)


@app.post("/compare", dependencies=[Depends(verify_api_key)])
def compare(req: DocIdsRequest):
    return comparison_service.compare_documents(req.doc_ids, focus_topic=req.topic)


@app.post("/conflicts", dependencies=[Depends(verify_api_key)])
def conflicts(req: DocIdsRequest):
    return conflict_service.detect_conflicts(req.doc_ids)


@app.post("/knowledge-graph", dependencies=[Depends(verify_api_key)])
def knowledge_graph(req: DocIdsRequest):
    _, triples = kg_service.extract_graph(doc_ids=req.doc_ids or None)
    return {"triples": triples}


@app.post("/insights", dependencies=[Depends(verify_api_key)])
def insights(req: DocIdsRequest):
    return analysis_service.generate_insights(doc_ids=req.doc_ids or None, topic=req.topic)

