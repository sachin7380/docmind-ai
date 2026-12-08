
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.search import AskRequest, AskResponse, SourceReference
from app.services.retrieval_service import search_similar_chunks
from app.services.llm_service import generate_answer


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ask",
    tags=["Ask AI"]
)


@router.post("/", response_model=AskResponse)
def ask_documents(
    request: AskRequest,
    db: Session = Depends(get_db)
):
    # 1. Retrieve relevant document chunks
    # 2. Generate an answer using Gemini
    # (both steps call Gemini, so either can fail)
    try:
        retrieved_chunks = search_similar_chunks(
            db=db,
            query=request.question,
            top_k=request.top_k
        )

        answer = generate_answer(
            question=request.question,
            retrieved_chunks=retrieved_chunks
        )
    except Exception:
        logger.exception("Answer generation failed")
        raise HTTPException(
            status_code=502,
            detail="The AI service failed to generate an answer. Please try again."
        )

    # 3. Build source references from actual retrieved chunks
    sources = [
        SourceReference(
            document_id=chunk["document_id"],
            filename=chunk["filename"],
            chunk_id=chunk["chunk_id"],
            chunk_index=chunk["chunk_index"],
            content=chunk["content"],
            distance=chunk["distance"]
        )
        for chunk in retrieved_chunks
    ]

    # 4. Return the final response
    return AskResponse(
        question=request.question,
        answer=answer,
        sources=sources
    )
