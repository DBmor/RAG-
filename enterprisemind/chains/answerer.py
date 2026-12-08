"""STEP 4 - GENERATE: grounded, cited answer (one Gemini call)."""
from chains.prompts import ANSWER_PROMPT
from core.schemas import GroundedAnswer


def build_answerer(llm):
    return ANSWER_PROMPT | llm.with_structured_output(GroundedAnswer)


def build_context(items: list[dict], notes: list[str]) -> str:
    """Number every item [1], [2]... so the model can cite them."""
    for n, it in enumerate(items, start=1):
        it["id"] = n
    text = "\n\n".join(f"[{it['id']}] SOURCE: {it['label']}\n{it['text']}" for it in items)
    if notes:
        text += "\n\n" + "\n".join(notes)
    return text


def generate(answerer, role: str, history_msgs: list, context: str, question: str) -> GroundedAnswer | None:
    return answerer.invoke(
        {"role": role, "history": history_msgs, "context": context, "question": question}
    )
