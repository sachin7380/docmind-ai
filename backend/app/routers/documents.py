# from fastapi import APIRouter, UploadFile, File, HTTPException
# from app.schemas.documents import DocumentResponse
# from app.services.document_extractor import extract_text
# from pathlib import Path
# from app.services.chunker import chunk_text
# from app.services.embedding_service import generate_embeddings

# router = APIRouter(prefix="/documnets",tags =["Documents"])

# ALLOWED_EXTENTIONS = {".pdf", ".docx",  ".txt"}

# @router.post("/upload",response_model = DocumentResponse)
# async def upload_file(file : UploadFile = File(...)) -> DocumentResponse:
#     if not file.filename:
#         raise HTTPException(
#             status_code  = 400,
#             detail = "file name missing"
#         )

#     extension = Path(file.filename).suffix.lower()
#     if extension not in ALLOWED_EXTENTIONS:
#         raise HTTPException(
#             status_code =  400,
#             detail = "unsupported file type. only allowed .pdf, .txt, .doc"
#         )
#     content = await file.read()

#     try :
#         extracted_text = extract_text(filename = file.filename, content = content)
#         chunks = chunk_text( extracted_text,chunk_size =1000,overlap =200)
#         embeddings = generate_embeddings(chunks)

#         if len(chunks) != len(embeddings):
#             raise ValueError("Chunk and embedding counts do not match")

#         if any(len(vector) != EMBEDDING_DIM for vector in embeddings):
#             raise ValueError("Unexpected embedding dimensions")
# #         embedding_result = run_embedding_check()
# #         vector: list[float] = (
# #         embedding_result.embeddings[0].values
# #         if embedding_result.embeddings and embedding_result.embeddings[0].values
# #         else []
# # )
        
    

#     except Exception as exc:
#         raise HTTPException(
#             status_code = 422,
#             detail=f"Failed to extract document text: {str(exc)}"
#         )
    
#     return {
#         "filename" : file.filename,
#         "content_type" : file.content_type,
#         "size_bytes" : len(content),
#         "extracted_text" : extracted_text,
#         "chunks" : chunks,
#         "check" : vector,
#         "message" : "file uploaded succesfully"

#     }





from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session
import logging


from app.database import get_db
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.schemas.documents import DocumentResponse, DocumentSummary
from app.services.document_extractor import extract_text
from app.services.chunker import chunk_text
from app.services.embedding_service import generate_embeddings
from app.config import EMBEDDING_DIM

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# Limits for the public demo, so one upload can't exhaust the Gemini quota
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CHUNKS = 100  # Gemini batch embedding accepts at most 100 texts per call


@router.get("/", response_model=list[DocumentSummary])
def list_documents(db: Session = Depends(get_db)) -> list[DocumentSummary]:
    chunk_count = (
        select(func.count(DocumentChunk.id))
        .where(DocumentChunk.document_id == Document.id)
        .scalar_subquery()
    )
    rows = db.execute(
        select(Document, chunk_count.label("total_chunks"))
        .order_by(Document.created_at.desc())
    ).all()

    return [
        DocumentSummary(
            id=document.id,
            filename=document.filename,
            size_bytes=document.size_bytes,
            total_chunks=total_chunks,
            created_at=document.created_at,
        )
        for document, total_chunks in rows
    ]


@router.post("/upload", response_model=DocumentResponse)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
) -> DocumentResponse:

    # 1. Validate filename
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="File name missing"
        )

    # 2. Validate extension
    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed: PDF, DOCX, TXT"
        )

    content = await file.read(MAX_UPLOAD_BYTES + 1)

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File too large. Maximum size is 5 MB."
        )

    # 3. Extract text, create chunks and generate embeddings
    try:
        extracted_text = extract_text(
            filename=file.filename,
            content=content
        )

        if not extracted_text.strip():
            raise ValueError("Document contains no extractable text")

        chunks = chunk_text(
            extracted_text,
            chunk_size=1000,
            overlap=200
        )

        if len(chunks) > MAX_CHUNKS:
            raise ValueError(
                f"Document is too long for this demo ({len(chunks)} chunks, "
                f"limit {MAX_CHUNKS}, roughly 80,000 characters)"
            )

        embeddings = generate_embeddings(chunks)

        if len(chunks) != len(embeddings):
            raise ValueError("Chunk and embedding counts do not match")

        if any(len(vector) != EMBEDDING_DIM for vector in embeddings):
            raise ValueError("Unexpected embedding dimensions")

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Document processing failed: {str(exc)}"
        )

    # 4. Save document and chunks in one transaction
    try:
        document = Document(
            filename=file.filename,
            content_type=file.content_type,
            size_bytes=len(content)
        )

        db.add(document)

        # Generate document ID
        db.flush()

        # Create chunk records
        chunk_records = [
            DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=chunk,
                embedding=embedding
            )
            for index, (chunk, embedding)
            in enumerate(zip(chunks, embeddings))
        ]

        db.add_all(chunk_records)

        # Commit everything together
        db.commit()

        return DocumentResponse(
            id=document.id,
            filename=document.filename,
            content_type=document.content_type,
            size_bytes=document.size_bytes,
            total_chunks=len(chunk_records),
            message="Document uploaded and processed successfully"
        )

    except Exception:
        db.rollback()

        logger.exception("Failed to save document to database")

        raise HTTPException(
            status_code=500,
            detail="Failed to save document to database. Check backend logs."
        )
