"""embedding 768 dims with hnsw index

Existing embeddings cannot be converted between sizes, so the column is
recreated empty. Run `python reembed.py` afterwards to refill it.

Revision ID: c3a1f0d2e9b7
Revises: 8bcbb11c965a
Create Date: 2026-12-07 20:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import pgvector.sqlalchemy


revision: str = 'c3a1f0d2e9b7'
down_revision: Union[str, Sequence[str], None] = '8bcbb11c965a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column('document_chunks', 'embedding')
    op.add_column(
        'document_chunks',
        sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=768), nullable=True)
    )
    op.create_index(
        'ix_document_chunks_embedding_hnsw',
        'document_chunks',
        ['embedding'],
        postgresql_using='hnsw',
        postgresql_ops={'embedding': 'vector_cosine_ops'},
    )


def downgrade() -> None:
    op.drop_index('ix_document_chunks_embedding_hnsw', table_name='document_chunks')
    op.drop_column('document_chunks', 'embedding')
    op.add_column(
        'document_chunks',
        sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=3072), nullable=True)
    )
