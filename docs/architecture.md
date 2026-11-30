# Architecture decisions

- **Local embeddings:** `all-MiniLM-L6-v2` embeds both chunks and questions on the user's machine.
- **Qdrant:** self-hosted vector DB. Each point stores a vector plus original chunk text and source metadata.
- **Gemini:** answer generation. Retrieved excerpts are sent to Gemini at question time.
- **SQLite:** document catalogue and point-ID mapping for reliable deletion.
- **Temporary attachments:** processed and searched in memory; not written to persistent Qdrant.
- **Routing:** deterministic Python rules select persistent RAG, temporary attachment RAG or hybrid retrieval. An LLM-assisted router can be added later.

## Current limitations
- Scanned PDFs require OCR, not included yet.
- DOCX page numbers are unavailable in this extractor.
- Statement transaction extraction and SQL analytics are a later milestone.
- No authentication or multi-user isolation; keep the app local.
- No background job queue, reranker or automated evaluation yet.
