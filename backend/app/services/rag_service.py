from pathlib import Path
from uuid import uuid4
import json
import string
import numpy as np
from qdrant_client import models

from backend.app.core.config import DOCUMENTS_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, TOP_K
from backend.app.services.document_processor import extract_pages, chunk_pages
from backend.app.services.embedding_service import embed_texts, embed_query
from backend.app.services.llm_service import generate_grounded_answer
from backend.app.services.query_router import choose_route
from backend.app.storage.qdrant_store import upsert_chunks, search_chunks, delete_points
from backend.app.storage import sqlite_store


def _is_greeting(question: str):
    normalized = question.casefold().strip().strip(string.punctuation).strip()
    return normalized in {
        "hi",
        "hi there",
        "hello",
        "hello there",
        "hey",
        "hey there",
        "good morning",
        "good afternoon",
        "good evening",
    }


def _safe_filename(filename: str):
    return Path(filename).name.replace("\\", "_").replace("/", "_")


def index_document(filename: str, file_bytes: bytes):
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX files are supported.")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("File is larger than the 20 MB upload limit.")

    pages = extract_pages(filename, file_bytes)
    chunks = chunk_pages(pages)
    if not chunks:
        raise ValueError(
            "No readable text found. Scanned-PDF OCR is not included in this version."
        )

    vectors = embed_texts([chunk["text"] for chunk in chunks])
    document_id = str(uuid4())
    safe_name = _safe_filename(filename)

    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    stored_path = DOCUMENTS_DIR / f"{document_id}_{safe_name}"
    stored_path.write_bytes(file_bytes)

    point_ids, points = [], []
    for chunk, vector in zip(chunks, vectors):
        point_id = str(uuid4())
        point_ids.append(point_id)
        points.append(models.PointStruct(
            id=point_id,
            vector=vector,
            payload={
                "document_id": document_id,
                "filename": safe_name,
                "page_number": chunk["page_number"],
                "text": chunk["text"],
                "source_type": "persistent",
            },
        ))

    try:
        upsert_chunks(points)
        sqlite_store.add_document(
            document_id, safe_name, stored_path, extension.lstrip("."), point_ids
        )
    except Exception:
        delete_points(point_ids)
        stored_path.unlink(missing_ok=True)
        raise

    return {
        "document_id": document_id,
        "filename": safe_name,
        "chunk_count": len(chunks),
        "message": "Document indexed successfully.",
    }


def list_documents():
    return sqlite_store.list_documents()


def delete_document(document_id: str):
    document = sqlite_store.get_document(document_id)
    if not document:
        return False
    point_ids = json.loads(document["point_ids"])
    delete_points(point_ids)
    Path(document["file_path"]).unlink(missing_ok=True)
    sqlite_store.remove_document(document_id)
    return True


def _temporary_attachment_context(filename: str, file_bytes: bytes, question_vector):
    pages = extract_pages(filename, file_bytes)
    chunks = chunk_pages(pages)
    if not chunks:
        raise ValueError("No readable text found in the attached document.")

    vectors = np.asarray(embed_texts([c["text"] for c in chunks]), dtype=np.float32)
    query = np.asarray(question_vector, dtype=np.float32)
    scores = vectors @ query  # normalized embeddings: dot product is cosine similarity
    best_indices = np.argsort(scores)[::-1][:TOP_K]

    return [{
        "filename": _safe_filename(filename),
        "page_number": chunks[int(i)]["page_number"],
        "text": chunks[int(i)]["text"],
        "score": float(scores[i]),
        "source_type": "temporary_attachment",
    } for i in best_indices]


def answer_question(
    question: str,
    document_id: str | None = None,
    attachment_filename: str | None = None,
    attachment_bytes: bytes | None = None,
    include_library: bool = False,
):
    if _is_greeting(question):
        return {
            "answer": (
                "Hi! I can help answer questions about your uploaded or saved "
                "documents. What would you like to know?"
            ),
            "route": "conversation",
            "retrieved_chunks": 0,
            "sources": [],
        }

    has_attachment = attachment_bytes is not None
    route = choose_route(has_attachment, include_library, document_id)
    query_vector = embed_query(question)
    context = []

    if has_attachment:
        context.extend(_temporary_attachment_context(
            attachment_filename or "attachment", attachment_bytes, query_vector
        ))

    if not has_attachment or include_library:
        points = search_chunks(
            query_vector=query_vector,
            limit=TOP_K,
            document_id=document_id if not has_attachment else None,
        )
        for point in points:
            payload = point.payload or {}
            context.append({
                "filename": payload.get("filename", "Unknown document"),
                "page_number": payload.get("page_number"),
                "text": payload.get("text", ""),
                "score": float(point.score) if point.score is not None else None,
                "source_type": "persistent_knowledge_base",
            })

    context = [item for item in context if item.get("text")]
    answer = generate_grounded_answer(question, context)

    sources, seen = [], set()
    for item in context:
        key = (item["filename"], item["page_number"], item["source_type"])
        if key not in seen:
            seen.add(key)
            sources.append({
                "filename": item["filename"],
                "page_number": item["page_number"],
                "source_type": item["source_type"],
                "score": item.get("score"),
            })

    return {
        "answer": answer,
        "route": route,
        "retrieved_chunks": len(context),
        "sources": sources,
    }
