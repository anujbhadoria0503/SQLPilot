from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
import uuid
import re
from app.db.models import Document
from app.db.connection import session_scope
# Create Qdrant client
client = QdrantClient(
    path="./qdrant_data"
)
# Define Qdrant collection name
COLLECTION_NAME = "documents"
# Save document embeddings to Qdrant
def save_embeddings(
    chunks,
    embeddings,
    filename,
    session_id=None,
):
    if chunks is None or len(chunks) == 0:
        print("No chunks to save.")
        return
    if embeddings is None or len(embeddings) == 0:
        print("No embeddings to save.")
        return
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=len(embeddings[0]),
                distance=Distance.COSINE,
            ),
        )
        print(
            f"Created Qdrant collection: {COLLECTION_NAME}"
        )
    points = []
    for chunk, embedding in zip(chunks, embeddings):
        point_id = str(uuid.uuid4())
        text = chunk.get("text", "")
        chunk_type = chunk.get("type", "paragraph")
        page = chunk.get("page")
        last_page = chunk.get("last_page", page)
        heading = chunk.get("heading", "")
        points.append(
            PointStruct(
                id=point_id,
                vector=embedding.tolist(),
                payload={
                    "text": text,
                    "filename": filename,
                    "session_id": session_id,
                    "type": chunk_type,
                    "page": page,
                    "last_page": last_page,
                    "heading": heading,
                },
            )
        )
        with session_scope() as session:
            document = Document(
                id=point_id,
                filename=filename,
                chunk=text,
                session_id=session_id,
            )
            session.add(document)
            session.commit()
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
    )
    print(
        f"Saved {len(points)} embeddings to Qdrant."
    )
# Extract identifier from question
def extract_identifier(question):
    if not question:
        return None
    match = re.search(
        r"\b[A-Za-z]{2,10}-\d{1,10}\b",
        question,
    )
    if match:
        return match.group(0)
    return None
# Extract registration ID from question
def extract_reg_id(question):
    return extract_identifier(question)
# Search Qdrant by registration ID
def search_by_reg_id(
    reg_id,
    limit=5,
    filename=None,
    session_id=None,
):
    matches = []
    offset = None
    while True:
        points, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for point in points:
            payload = point.payload or {}
            if session_id is not None:
                if payload.get("session_id") != session_id:
                    continue
            if filename:
                if payload.get("filename") != filename:
                    continue
            text = payload.get("text", "")
            pattern = (
                r"(?<![A-Za-z0-9])"
                + re.escape(reg_id)
                + r"(?![A-Za-z0-9])"
            )
            if re.search(
                pattern,
                text,
                re.IGNORECASE,
            ):
                matches.append(
                    {
                        "id": str(point.id),
                        "score": 1.0,
                        "text": text,
                        "filename": payload.get(
                            "filename",
                            "",
                        ),
                        "type": payload.get(
                            "type",
                            "",
                        ),
                        "page": payload.get("page"),
                        "last_page": payload.get(
                            "last_page"
                        ),
                        "heading": payload.get(
                            "heading",
                            "",
                        ),
                    }
                )
        if next_offset is None:
            break
        offset = next_offset
    return matches[:limit]
# Perform semantic vector search
def semantic_search(
    question_embedding,
    top_k=5,
    filename=None,
    session_id=None,
):
    query_filter_conditions = []
    if session_id is not None:
        query_filter_conditions.append(
            FieldCondition(
                key="session_id",
                match=MatchValue(
                    value=session_id
                ),
            )
        )
    if filename:
        query_filter_conditions.append(
            FieldCondition(
                key="filename",
                match=MatchValue(
                    value=filename
                ),
            )
        )
    query_filter = None
    if query_filter_conditions:
        query_filter = Filter(
            must=query_filter_conditions
        )
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=question_embedding.tolist(),
        query_filter=query_filter,
        limit=top_k,
    )
    relevant_chunks = []
    for result in results.points:
        payload = result.payload or {}
        relevant_chunks.append(
            {
                "id": str(result.id),
                "score": float(result.score),
                "text": payload.get(
                    "text",
                    "",
                ),
                "filename": payload.get(
                    "filename",
                    "",
                ),
                "type": payload.get(
                    "type",
                    "",
                ),
                "page": payload.get("page"),
                "last_page": payload.get(
                    "last_page"
                ),
                "heading": payload.get(
                    "heading",
                    "",
                ),
            }
        )
    return relevant_chunks
# Choose exact identifier or semantic search
def search_similar(
    question_embedding,
    top_k=5,
    question=None,
    filename=None,
    session_id=None,
):
    if question:
        identifier = extract_identifier(
            question
        )
        if identifier:
            print(
                f"\nExact identifier detected: {identifier}"
            )
            exact_results = search_by_reg_id(
                identifier,
                limit=top_k,
                filename=filename,
                session_id=session_id,
            )
            if exact_results:
                print(
                    f"Exact identifier matches found: "
                    f"{len(exact_results)}"
                )
                return exact_results
            print(
                "No exact identifier match found."
            )
    print(
        "Using semantic Qdrant search..."
    )
    return semantic_search(
        question_embedding,
        top_k=top_k,
        filename=filename,
        session_id=session_id,
    )