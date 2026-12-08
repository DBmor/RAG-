"""Data shapes shared by every module."""
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field


class Analysis(BaseModel):
    """Output of the ANALYZE step."""
    standalone_question: str = Field(description="Question rewritten so it needs no chat history")
    route: Literal["documents", "database", "both"]
    db_intent: Literal["orders", "tickets", "leave_balance", "none"]


class GroundedAnswer(BaseModel):
    """Output of the GENERATE step."""
    answer: str = Field(description="Answer with [n] citations after each factual sentence")
    found: bool = Field(description="False if the context does not contain the answer")
    cited_ids: list[int] = Field(description="Context numbers actually used", default_factory=list)
    llm_confidence: Literal["HIGH", "MEDIUM", "LOW"]


@dataclass
class Result:
    """What the UI receives."""
    answer: str
    confidence: str  # HIGH / MEDIUM / LOW
    score: float  # 0-1 retrieval strength behind the answer
    found: bool
    sources: list[dict] = field(default_factory=list)
    debug: dict = field(default_factory=dict)
