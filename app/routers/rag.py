# app/routers/rag.py
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_db
from app.models.faq import FAQ
from app.services.rag_service import get_answer, seed_collection

router = APIRouter()


class Question(BaseModel):
    question: str


@router.post("/rag/search")
def rag_search(q: Question):
    result = get_answer(q.question)
    return JSONResponse(result)


@router.get("/rag/seed")
def rag_seed(db: Session = Depends(get_db)):
    """
    Populate the ChromaDB vector store from the FAQ table.
    Safe to call multiple times — uses upsert so no duplicates.
    """
    faqs = db.query(FAQ).all()
    if not faqs:
        return JSONResponse(
            {"status": "error", "message": "FAQ table is empty. Call /faq/seed first."},
            status_code=400,
        )

    documents = [
        {
            "id": str(faq.id),
            "text": f"{faq.question}\n{faq.answer}",
            "metadata": {"category": faq.category or "", "faq_id": faq.id},
        }
        for faq in faqs
    ]

    try:
        count = seed_collection(documents)
        return JSONResponse({"status": "seeded", "count": count})
    except RuntimeError as e:
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@router.get("/rag/status")
def rag_status():
    """Quick health-check — returns how many docs are in the vector store."""
    from app.services.rag_service import _load_collection
    col = _load_collection()
    if col is None:
        return JSONResponse({"status": "unavailable", "count": 0})
    return JSONResponse({"status": "ok", "count": col.count()})
