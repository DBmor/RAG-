"""CLI: index every PDF under documents/.   Run:  python run_ingest.py"""
from ingestion.indexer import ingest_folder
from retrieval.vector_store import get_vectorstore

if __name__ == "__main__":
    store = get_vectorstore()
    for name, n in ingest_folder(store).items():
        print(f"{name:55s} {n:3d} chunks")
    print("Total chunks in Chroma:", store._collection.count())
