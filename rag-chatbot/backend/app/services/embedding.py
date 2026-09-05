from sentence_transformers import SentenceTransformer
# Load embedding model
model = SentenceTransformer(
    "BAAI/bge-large-en-v1.5"
)
# Create embeddings for document chunks
def create_embeddings(chunks):
    if not chunks:
        return []
    texts = [
        chunk["text"]
        for chunk in chunks
    ]
    embeddings = model.encode(
        texts,
        normalize_embeddings=True
    )
    return embeddings