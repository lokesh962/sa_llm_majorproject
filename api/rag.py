import os
from typing import Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel

from rag import rag_pipeline, chat_history, load_all_documents, get_retriever

router = APIRouter()


class QueryRequest(BaseModel):
    query: str
    source_file: Optional[str] = None


@router.post("/query")
def query(req: QueryRequest):

    answer, sources = rag_pipeline(req.query, latest_only=True, source_file=req.source_file)

    return {
        "answer": answer,
        "sources": sources,
        "retrieved_count": len(sources),
        "source_file": req.source_file
    }


@router.get("/debug/documents")
def debug_documents():
    docs = load_all_documents()
    return [
        {
            "source": d.metadata.get("source"),
            "metadata": d.metadata,
            "snippet": d.page_content[:200]
        }
        for d in docs
    ]


@router.post("/clear-history")
def clear_chat_history():
    from rag import chat_history
    chat_history.clear()
    return {"message": "Chat history cleared"}
    return {
        "retriever": True,
        "count": len(docs),
        "docs": [
            {
                "source": d.metadata.get("source"),
                "metadata": d.metadata,
                "snippet": d.page_content[:200]
            }
            for d in docs
        ]
    }


@router.get("/debug/status")
def debug_status():
    docs = load_all_documents()
    retriever = get_retriever()
    return {
        "data_directory": os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
        "document_count": len(docs),
        "retriever_available": retriever is not None,
        "retrieved_docs_sample": [
            {
                "source": d.metadata.get("source"),
                "snippet": d.page_content[:120]
            }
            for d in docs[:3]
        ]
    }


from database import SessionLocal
from model import ChatHistory


@router.get("/history")
def get_history():

    db = SessionLocal()

    history = (
        db.query(ChatHistory)
        .order_by(ChatHistory.id.asc())
        .all()
    )

    db.close()

    return [
        {
            "role": h.role,
            "content": h.content
        }
        for h in history
    ]