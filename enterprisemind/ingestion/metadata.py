"""Metadata rules: how a PDF's name/folder/first page become Chroma metadata."""
import re
from pathlib import Path

import config


def title_from_name(path: Path) -> str:
    """01_HR_Leave_Policy_2025.pdf -> 'HR Leave Policy 2025'"""
    return re.sub(r"^\d+[_\-\s]*", "", path.stem).replace("_", " ").strip()


def version_from_name(path: Path) -> str:
    """The year in the file name is the document version; otherwise '1.0'."""
    m = re.search(r"(20\d{2})", path.stem)
    return m.group(1) if m else "1.0"


def effective_date_from_text(first_page_text: str) -> str:
    m = re.search(r"Effective\s*Date\s*[:\-]?\s*([^\n]+)", first_page_text, re.I)
    return m.group(1).strip() if m else "unknown"


def rule_for_folder(path: Path, root: str) -> tuple[str, str]:
    """documents/HR/x.pdf -> ('HR', 'Internal'). Unknown folder -> safest default (Internal)."""
    parts = path.relative_to(root).parts
    folder = parts[0] if len(parts) > 1 else ""
    return config.FOLDER_RULES.get(folder, config.DEFAULT_RULE)


def build_metadata(path: Path, page: int, department: str, classification: str, effective_date: str) -> dict:
    return {
        "source_file": path.name,
        "doc_title": title_from_name(path),
        "page": page,  # 1-based, used in citations
        "department": department,
        "access_classification": classification,
        "document_version": version_from_name(path),
        "effective_date": effective_date,
    }
