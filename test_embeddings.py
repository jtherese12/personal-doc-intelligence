
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

sentences = [
    "The tenant must pay rent every month.",
    "The landlord is responsible for property maintenance."
]

embeddings = model.encode(sentences)

print("Shape:", embeddings.shape)
print("First vector dimensions:", embeddings[0][:5])
