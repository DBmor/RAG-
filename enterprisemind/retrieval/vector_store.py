"""ChromaDB access: create the store, build metadata filters, search with a relevance threshold."""
from langchain_chroma import Chroma

import config
from core.llm import get_embeddings


def get_vectorstore() -> Chroma:
    return Chroma(
        collection_name=config.COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=config.CHROMA_DIR,
        collection_metadata={"hnsw:space": "cosine"},  # relevance score = 1 - cosine distance
    )


def build_filter(role: str, version: str | None = None):
    """Role-based access + optional policy-version filter."""
    conds = []
    if role == "customer":
        conds.append({"access_classification": "Public"})
    if version:
        conds.append({"document_version": version})
    if not conds:
        return None
    return conds[0] if len(conds) == 1 else {"$and": conds}


def search_docs(vs: Chroma, query: str, role: str, version: str | None = None, k: int = config.TOP_K):
    """Returns [(Document, score)] with weak matches already removed."""
    hits = vs.similarity_search_with_relevance_scores(query, k=k, filter=build_filter(role, version))
    return [(d, s) for d, s in hits if s >= config.MIN_RELEVANCE]


def doc_to_item(doc, score: float) -> dict:
    """Context item for the answer step. The label is what the user sees as the citation."""
    m = doc.metadata
    label = f"{m['doc_title']} (v{m['document_version']}), page {m['page']}"
    return {"kind": "doc", "label": label, "text": doc.page_content, "score": float(score)}
