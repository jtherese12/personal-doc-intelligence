from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from backend.app.core.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, DATA_DIR
from backend.app.api.schemas import DocumentResponse, ChatResponse
from backend.app.services import rag_service
from backend.app.storage.qdrant_store import initialize_collection
from backend.app.storage.sqlite_store import initialize_sqlite


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    initialize_sqlite()
    initialize_collection()
    yield


app = FastAPI(
    title="Personal Document Intelligence API",
    description="Local-first document ingestion and conversational RAG API.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or "uploaded_file"
    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX are supported.")
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds the 20 MB limit.")
    try:
        return rag_service.index_document(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Document indexing failed: {exc}")


@app.get("/documents")
def get_documents():
    return {"documents": rag_service.list_documents()}


@app.delete("/documents/{document_id}")
def remove_document(document_id: str):
    if not rag_service.delete_document(document_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"message": "Document and its vectors were deleted."}


@app.post("/chat", response_model=ChatResponse)
async def chat(
    question: str = Form(...),
    document_id: str | None = Form(default=None),
    include_library: bool = Form(default=False),
    attachment: UploadFile | None = File(default=None),
):
    question = question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    attachment_bytes, attachment_filename = None, None
    if attachment is not None:
        attachment_filename = attachment.filename or "attachment"
        if Path(attachment_filename).suffix.lower() not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Attachment must be PDF or DOCX.")
        attachment_bytes = await attachment.read()
        if len(attachment_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Attachment exceeds the 20 MB limit.")

    try:
        return rag_service.answer_question(
            question=question,
            document_id=document_id,
            attachment_filename=attachment_filename,
            attachment_bytes=attachment_bytes,
            include_library=include_library,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Question answering failed: {exc}")
