
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.search import SearchRequest, SearchResponse
from app.services.retrieval_service import search_similar_chunks


router = APIRouter(
    prefix="/search",
    tags=["Search"]
)


@router.post("/", response_model=SearchResponse)
def search_documents(
    request: SearchRequest,
    db: Session = Depends(get_db)
):
    results = search_similar_chunks(
        db=db,
        query=request.query,
        top_k=request.top_k
    )

    return SearchResponse(
        query=request.query,
        total_results=len(results),
        results=results
    )
