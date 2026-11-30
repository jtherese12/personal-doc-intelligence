from backend.app.services.document_processor import chunk_pages


def test_chunk_pages_preserves_page_number():
    pages = [{"page_number": 3, "text": "A " * 1200}]
    chunks = chunk_pages(pages, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(chunk["page_number"] == 3 for chunk in chunks)


def test_chunk_pages_empty_input():
    assert chunk_pages([]) == []
