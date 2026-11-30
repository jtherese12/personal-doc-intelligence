from google import genai
from backend.app.core.config import GEMINI_API_KEY, GEMINI_MODEL


def generate_grounded_answer(question: str, context_blocks: list[dict]):
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add your key to .env and restart FastAPI."
        )
    if not context_blocks:
        return (
            "I couldn't find relevant information in the supplied documents. "
            "Try a more specific question or index the relevant document first."
        )

    context = "\n\n".join(
        f"[Source {i}: {item['filename']}, page "
        f"{item['page_number'] if item['page_number'] is not None else 'not available'}]\n"
        f"{item['text']}"
        for i, item in enumerate(context_blocks, start=1)
    )

    prompt = f"""
You are a careful personal document assistant.
Answer the user's question using ONLY the source excerpts below.
Do not invent dates, amounts, clauses, or facts.
If the excerpts do not contain the answer, say the documents do not provide enough
information. Distinguish direct facts from interpretation.
Cite supporting excerpts using [Source 1], [Source 2], etc.

SOURCE EXCERPTS:
{context}

USER QUESTION:
{question}

Write a concise, clear answer with source citations.
"""
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    return response.text or "The model did not return a text response."
