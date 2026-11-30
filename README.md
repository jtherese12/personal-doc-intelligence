# Personal Document Intelligence

A local-first document Q&A application for exploring personal documents. Upload PDF or DOCX files, retrieve relevant passages with semantic search, and ask questions in a conversational interface.

This portfolio project demonstrates document processing, local embedding generation, vector search, API design, and a Streamlit frontend. It is intended for local experimentation, not as a production service or a substitute for professional advice.

## What it does

- Index PDF and DOCX files into a persistent personal library.
- Extract text, split it into overlapping chunks, and create embeddings locally with Sentence Transformers.
- Search indexed passages in Qdrant and use Google Gemini to generate concise, source-grounded answers.
- Show source documents and page numbers where available (PDF page numbers are retained; DOCX page numbers are not available).
- Ask questions about a temporary PDF or DOCX attachment without adding it to the persistent library.
- Optionally include the saved library when asking about a temporary attachment.
- List and delete indexed documents and their associated vectors.
- Reply to simple greetings without searching the document library.

The chat defaults to searching the most recently indexed saved document. Choose **All saved documents** to search the entire library.

## How it works

```text
Streamlit UI
    |
    v
FastAPI
    |-- PDF/DOCX text extraction and chunking
    |-- Sentence Transformers embeddings (local)
    |-- Qdrant vector search
    |-- SQLite document catalogue
    `-- Google Gemini answer generation
```

For permanent documents, the app stores the original file under `data/documents/`, document metadata in SQLite, and chunk text, metadata, and vectors in Qdrant. For temporary attachments, extraction and retrieval happen in memory; the app does not add their chunks to the permanent library.

## Technology

- **Python** — application and document processing
- **FastAPI** — upload, chat, and document-management API
- **Streamlit** — browser-based user interface
- **Sentence Transformers** (`all-MiniLM-L6-v2`) — local text embeddings
- **Qdrant** — vector database, run locally with Docker Compose
- **SQLite** — document catalogue and Qdrant point ID mapping
- **Google Gemini** — answer generation grounded in retrieved excerpts

## Privacy and data handling

Document extraction, chunking, embeddings, and retrieval run locally. When you ask a question, retrieved text excerpts are sent to the configured Google Gemini API to generate the answer. Temporary attachment contents are also sent as retrieved context when used for a question, but are not stored in the app's persistent document library.

Use synthetic or redacted documents for demos. Do not commit API keys, personal documents, or the local `data/` directory. This app has no authentication or multi-user isolation; keep it bound to localhost.

## Requirements

- Windows 10/11
- Python 3.11 or 3.12 (64-bit)
- Docker Desktop
- A Google Gemini API key

## Run locally (Windows PowerShell)

Run these commands from the repository's project root—the directory containing `backend/`, `frontend/`, and `requirements.txt`.

### 1. Create and activate a virtual environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If you use Python 3.11, replace `-3.12` with `-3.11`. If PowerShell blocks activation, allow it for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The embedding model is downloaded on first use; subsequent embedding inference runs locally.

### 3. Configure Gemini

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the `GEMINI_API_KEY` placeholder with your own key. Keep `.env` private; it is excluded by `.gitignore`.

### 4. Start Qdrant

Make sure Docker Desktop is running:

```powershell
docker compose up -d
docker compose ps
```

Qdrant's local dashboard is available at <http://localhost:6333/dashboard>.

To stop Qdrant while preserving its data:

```powershell
docker compose down
```

The named `qdrant_storage` volume preserves vectors. Avoid `docker compose down -v` unless you intend to delete that data.

### 5. Start the API

In the project root, with the virtual environment active:

```powershell
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI's interactive API documentation is at <http://127.0.0.1:8000/docs>.

### 6. Start the UI

Open a second terminal in the project root, activate `.venv`, and run:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

Open the app at <http://localhost:8501>.

## Use the app

1. In **My Documents**, upload a PDF or DOCX and select **Index document**.
2. In **Chat Assistant**, choose the saved-document scope and ask a question.
3. To ask about a one-off file, attach it in chat. Enable **Also search my saved documents** if you want to compare it with your library.
4. Review the listed sources and page numbers to check where an answer came from.

Only text-based PDFs are supported; scanned PDFs need OCR before they can be searched. DOCX page numbers are not extracted.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/documents/upload` | Index a PDF or DOCX |
| `GET` | `/documents` | List indexed documents |
| `DELETE` | `/documents/{document_id}` | Delete a document and its vectors |
| `POST` | `/chat` | Ask a question, optionally with a temporary attachment |

## Tests

Install pytest in the active environment and run the test suite:

```powershell
python -m pip install pytest
python -m pytest
```

## Current limitations

- Scanned-PDF OCR is not implemented.
- Statement transaction extraction and SQL analytics are not implemented; statements can be indexed and queried as text.
- No authentication, multi-user isolation, or background ingestion queue.
- No reranker or automated RAG quality evaluation.
- Generated answers can be incomplete or incorrect; verify important details against the cited source documents.
