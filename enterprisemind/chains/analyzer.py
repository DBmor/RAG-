"""STEP 1 - ANALYZE: memory-aware question rewriting + routing (one Gemini call)."""
from chains.prompts import ANALYZE_PROMPT
from core.schemas import Analysis

ALLOWED_INTENTS = {"customer": {"orders", "tickets"}, "employee": {"leave_balance"}}


def build_analyzer(llm):
    return ANALYZE_PROMPT | llm.with_structured_output(Analysis)


def analyze(analyzer, question: str, role: str, history_msgs: list) -> Analysis:
    try:
        a = analyzer.invoke({"role": role, "history": history_msgs, "question": question})
    except Exception:
        a = None
    if a is None:  # model failed to format -> safe default
        a = Analysis(standalone_question=question, route="documents", db_intent="none")

    if a.db_intent not in ALLOWED_INTENTS[role]:  # role guard: customers never read HR data and vice versa
        a.db_intent = "none"
    if a.db_intent == "none" and a.route != "documents":
        a.route = "documents"
    return a
