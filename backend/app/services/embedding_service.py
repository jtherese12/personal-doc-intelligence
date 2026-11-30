from functools import lru_cache
from sentence_transformers import SentenceTransformer
from backend.app.core.config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_embedding_model():
    # Model download happens on first use; inference then runs locally.
    return SentenceTransformer(EMBEDDING_MODEL)


def embed_texts(texts):
    if not texts:
        return []
    vectors = get_embedding_model().encode(
        texts, normalize_embeddings=True, convert_to_numpy=True,
        show_progress_bar=False
    )
    return vectors.tolist()


def embed_query(text):
    return embed_texts([text])[0]
