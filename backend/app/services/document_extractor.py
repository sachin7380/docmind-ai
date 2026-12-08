from io import BytesIO
from pathlib import Path
from docx import Document
from pypdf import PdfReader


def extract_text(filename: str, content: bytes) -> str:
  extension = Path(filename).suffix.lower()

  if extension == ".txt":
    text = content.decode("utf-8", errors="replace")

  elif extension == ".pdf":
    pdf = PdfReader(BytesIO(content))
    text = "\n".join(page.extract_text() or "" for page in pdf.pages)

  elif extension == ".docx":
    document = Document(BytesIO(content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)

  else:
    raise ValueError(f"Unsupported file type: {extension or 'none'}")

  # Postgres text columns cannot store NUL characters (common in PDFs)
  return text.replace("\x00", "").strip()