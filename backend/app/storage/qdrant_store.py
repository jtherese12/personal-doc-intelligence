from qdrant_client import QdrantClient, models
from backend.app.core.config import QDRANT_URL, QDRANT_COLLECTION, EMBEDDING_DIMENSION

""""
qdrant_store.py is the communication layer between our Python application and the Qdrant database.
It manages storing, searching and deleting vectors in Qdrant.
"""


_client = None


def get_client():
    global _client
    if _client is None:
        _client = QdrantClient(url=QDRANT_URL, timeout=30)
    return _client


def initialize_collection():
    client = get_client()
    if not client.collection_exists(QDRANT_COLLECTION):
        client.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=models.VectorParams(
                size=EMBEDDING_DIMENSION, distance=models.Distance.COSINE
            ),
        )


def upsert_chunks(points):
    get_client().upsert(collection_name=QDRANT_COLLECTION, points=points, wait=True)


def search_chunks(query_vector, limit=5, document_id=None):
    query_filter = None
    if document_id:
        query_filter = models.Filter(must=[
            models.FieldCondition(
                key="document_id", match=models.MatchValue(value=document_id)
            )
        ])
    response = get_client().query_points(
        collection_name=QDRANT_COLLECTION,
        query=query_vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True,
    )
    return response.points


def delete_points(point_ids):
    if point_ids:
        get_client().delete(
            collection_name=QDRANT_COLLECTION, points=point_ids, wait=True
        )
