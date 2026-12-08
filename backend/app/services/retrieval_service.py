
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding_service import generate_query_embedding


def search_similar_chunks(
    db: Session,
    query: str,
    top_k: int = 3
) -> list[dict]:

    # 1. Convert the user's question into an embedding
    query_embedding = generate_query_embedding(query)

    # 2. Calculate cosine distance between query and stored embeddings
    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    )

    # 3. Find the closest matching chunks
    statement = (
        select(DocumentChunk, Document.filename, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .order_by(distance)
        .limit(top_k)
    )

    results = db.execute(statement).all()

    # 4. Format the retrieved results
    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": filename,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "distance": float(chunk_distance)
        }
        for chunk, filename, chunk_distance in results
    ]
