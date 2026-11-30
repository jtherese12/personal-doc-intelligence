import pytest

from backend.app.services import rag_service


def test_greeting_does_not_search_documents(monkeypatch):
    def unexpected_call(*args, **kwargs):
        pytest.fail("A greeting should not trigger document retrieval.")

    monkeypatch.setattr(rag_service, "embed_query", unexpected_call)
    monkeypatch.setattr(rag_service, "generate_grounded_answer", unexpected_call)

    result = rag_service.answer_question("Hello!")

    assert result["route"] == "conversation"
    assert result["retrieved_chunks"] == 0
    assert result["sources"] == []
    assert "What would you like to know?" in result["answer"]
