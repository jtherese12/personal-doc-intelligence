# Data flow

## Permanent ingestion
Upload -> validate -> extract PDF/DOCX text -> chunk -> local embeddings -> Qdrant upsert.
SQLite stores document metadata and point IDs. Original files are stored under `data/documents/`.

## Question answering
Question -> local embedding -> Qdrant similarity search (top-k) -> retrieved excerpts -> Gemini -> answer and citations.

## Temporary attachment
Attachment -> extract -> chunk -> local embeddings -> in-memory cosine similarity search -> Gemini.
Temporary chunks are not inserted into Qdrant or the permanent document catalogue.

## Hybrid
Temporary attachment context + persistent Qdrant results -> Gemini.
