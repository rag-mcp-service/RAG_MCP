import chromadb
from chromadb.config import Settings as ChromaSettings

from backend.app.config import settings
from backend.app.services.embedder import embed_texts, embed_query

_client: chromadb.PersistentClient | None = None


def get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _client


def _collection_name(project_name: str) -> str:
    safe = project_name.lower().replace(" ", "_").replace("-", "_")
    safe = "".join(c for c in safe if c.isalnum() or c == "_")
    if not safe or not safe[0].isalpha():
        safe = "proj_" + safe
    return safe[:63]


def store_chunks(project_name: str, chunks: list[dict]) -> int:
    client = get_client()
    col_name = _collection_name(project_name)

    try:
        client.delete_collection(col_name)
    except Exception:
        pass

    collection = client.get_or_create_collection(
        name=col_name,
        metadata={"hnsw:space": "cosine"},
    )

    batch_size = 100
    total_stored = 0

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["content"] for c in batch]
        metadatas = [c["metadata"] for c in batch]
        ids = [f"{col_name}_{i + j}" for j in range(len(batch))]

        embeddings = embed_texts(texts)

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        total_stored += len(batch)

    return total_stored


def query_similar(project_name: str, query: str, top_k: int | None = None, where: dict | None = None) -> list[dict]:
    client = get_client()
    col_name = _collection_name(project_name)

    try:
        collection = client.get_collection(col_name)
    except Exception:
        return []

    k = top_k or settings.top_k_retrieval
    count = collection.count()
    if count == 0:
        return []

    query_embedding = embed_query(query)

    kwargs: dict = {
        "query_embeddings": [query_embedding],
        "n_results": min(k, count),
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    results = collection.query(**kwargs)

    output = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        output.append({
            "content": doc,
            "metadata": meta,
            "similarity": 1 - dist,
        })

    return output


def get_all_documents(project_name: str, where: dict | None = None) -> list[dict]:
    client = get_client()
    col_name = _collection_name(project_name)

    try:
        collection = client.get_collection(col_name)
    except Exception:
        return []

    kwargs: dict = {"include": ["documents", "metadatas"]}
    if where:
        kwargs["where"] = where

    results = collection.get(**kwargs)

    output = []
    if results["documents"]:
        for doc, meta in zip(results["documents"], results["metadatas"]):
            output.append({"content": doc, "metadata": meta})

    return output


def get_collection_count(project_name: str) -> int:
    client = get_client()
    col_name = _collection_name(project_name)
    try:
        collection = client.get_collection(col_name)
        return collection.count()
    except Exception:
        return 0


def list_projects() -> list[str]:
    client = get_client()
    collections = client.list_collections()
    names = []
    for c in collections:
        if isinstance(c, str):
            names.append(c)
        else:
            names.append(c.name)
    return names


def delete_project(project_name: str) -> bool:
    client = get_client()
    col_name = _collection_name(project_name)
    try:
        client.delete_collection(col_name)
        return True
    except Exception:
        return False
