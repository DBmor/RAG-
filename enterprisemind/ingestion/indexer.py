"""PDF -> pages -> chunks -> embeddings -> ChromaDB."""
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from ingestion.metadata import build_metadata, effective_date_from_text, rule_for_folder


def ingest_pdf(vs: Chroma, path: Path, department: str, classification: str) -> int:
    """Index one PDF. Safe to re-run: old chunks of the same file are replaced."""
    path = Path(path)
    pages = PyPDFLoader(str(path)).load()  # one Document per page
    if not pages:
        return 0

    eff_date = effective_date_from_text(pages[0].page_content)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(pages)  # each chunk keeps its page number

    ids = []
    for i, chunk in enumerate(chunks):
        page_no = int(chunk.metadata.get("page", 0)) + 1  # PyPDF pages are 0-based
        chunk.metadata = build_metadata(path, page_no, department, classification, eff_date)
        ids.append(f"{path.name}:{i}")

    try:
        vs.delete(where={"source_file": path.name})  # remove stale chunks on re-ingest
    except Exception:
        pass
    vs.add_documents(chunks, ids=ids)
    return len(chunks)


def ingest_folder(vs: Chroma, root: str = config.DOCS_DIR) -> dict:
    """Index every PDF under documents/<Department folder>/ using config.FOLDER_RULES."""
    report = {}
    for pdf in sorted(Path(root).rglob("*.pdf")):
        dept, cls = rule_for_folder(pdf, root)
        report[pdf.name] = ingest_pdf(vs, pdf, dept, cls)
    return report
