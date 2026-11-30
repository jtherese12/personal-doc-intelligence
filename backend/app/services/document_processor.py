
from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from docx import Document


def extract_pages(filename: str, file_bytes: bytes):
    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        pages = []
        pdf = PdfReader(BytesIO(file_bytes))

        for page_number, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()

            if text:
                pages.append({
                    "page_number": page_number,
                    "text": text
                })

        return pages

    if extension == ".docx":
        document = Document(BytesIO(file_bytes))
        text = "\n".join(
            p.text for p in document.paragraphs if p.text.strip()
        ).strip()

        return [{"page_number": None, "text": text}] if text else []

    raise ValueError("Unsupported file type. Upload a PDF or DOCX.")


def chunk_pages(pages, chunk_size=1000, overlap=150):
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks = []

    for page in pages:
        text = " ".join(page["text"].split())
        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "page_number": page["page_number"],
                })

            if end == len(text):
                break

            start = end - overlap

    return chunks
