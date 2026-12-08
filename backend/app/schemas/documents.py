# from pydantic import BaseModel


# class DocumentResponse(BaseModel):
#     filename: str
#     content_type: str | None
#     size_bytes: int
#     extracted_text: str
#     chunks :list[str]
#     check : list[float]
#     message: str


from datetime import datetime

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    content_type: str | None
    size_bytes: int
    total_chunks: int
    message: str


class DocumentSummary(BaseModel):
    id: int
    filename: str
    size_bytes: int
    total_chunks: int
    created_at: datetime
