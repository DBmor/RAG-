"""Policy comparison: decide which document versions to compare."""
import re

import config

COMPARE_WORDS = re.compile(r"\b(compare|comparison|difference|differences|differ|changed?|vs|versus)\b", re.I)


def comparison_versions(question: str) -> list[str] | None:
    """Versions to compare, or None if this is not a comparison question."""
    years = sorted(set(re.findall(r"20\d{2}", question)))
    if len(years) >= 2:
        return years
    if COMPARE_WORDS.search(question) and re.search(r"leave|policy", question, re.I):
        return config.COMPARE_DEFAULT_VERSIONS
    return None
