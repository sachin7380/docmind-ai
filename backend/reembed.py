"""Fill in missing embeddings for stored chunks.

Run from backend/ after a migration that resets the embedding column:
    python reembed.py
"""
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Document, DocumentChunk  # noqa: F401  (registers both models)
from app.services.embedding_service import generate_embeddings

BATCH_SIZE = 100

with SessionLocal() as db:
    chunks = db.scalars(
        select(DocumentChunk).where(DocumentChunk.embedding.is_(None))
    ).all()

    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start:start + BATCH_SIZE]
        vectors = generate_embeddings([chunk.content for chunk in batch])
        for chunk, vector in zip(batch, vectors):
            chunk.embedding = vector
        db.commit()

    print(f"Re-embedded {len(chunks)} chunks")
