"""Orchestrator. Reads like the pipeline diagram - each step lives in its own module.

  1. ANALYZE   chains/analyzer.py     rewrite follow-up + choose route
  2. RETRIEVE  retrieval/*            ChromaDB and/or PostgreSQL
  3. GUARD     (here)                 nothing relevant -> refuse, no LLM call
  4. GENERATE  chains/answerer.py     grounded answer with [n] citations
  5. SCORE     chains/confidence.py   confidence rating
  6. REMEMBER  memory/chat_memory.py  save the turn
"""
from chains.analyzer import analyze, build_analyzer
from chains.answerer import build_answerer, build_context, generate
from chains.comparison import comparison_versions
from chains.confidence import score_confidence
from core.llm import get_chat_model
from core.schemas import Result
from memory.chat_memory import recent_messages, remember
from retrieval import sql_store
from retrieval.vector_store import doc_to_item, search_docs


class EnterpriseMind:
    def __init__(self, vectorstore):
        self.vs = vectorstore
        llm = get_chat_model()
        self.analyzer = build_analyzer(llm)
        self.answerer = build_answerer(llm)

    def ask(self, question: str, role: str, user_id: str, history) -> Result:
        msgs = recent_messages(history)

        # 1. ANALYZE
        a = analyze(self.analyzer, question, role, msgs)
        q = a.standalone_question
        debug = {"standalone_question": q, "route": a.route, "db_intent": a.db_intent}

        # 2. RETRIEVE
        items: list[dict] = []
        notes: list[str] = []

        if a.route in ("documents", "both"):
            versions = comparison_versions(q)  # policy comparison -> search each version separately
            debug["comparison_versions"] = versions
            if versions:
                for v in versions:
                    hits = search_docs(self.vs, q, role, version=v, k=4)
                    if not hits:
                        notes.append(f"NOTE: no excerpts were found for version {v}.")
                    items += [doc_to_item(d, s) for d, s in hits]
            else:
                items += [doc_to_item(d, s) for d, s in search_docs(self.vs, q, role)]

        if a.route in ("database", "both"):
            order_id, ticket_id = sql_store.extract_ids(q, question)
            view, rows = sql_store.fetch(a.db_intent, user_id, order_id, ticket_id)  # user_id from session
            debug["sql"] = {"view": view, "order_id": order_id, "ticket_id": ticket_id, "rows": len(rows)}
            if rows:
                items.append({"kind": "db", "label": f"PostgreSQL: {view}",
                              "text": sql_store.rows_to_text(rows), "score": None})

        debug["retrieved"] = [(i["label"], round(i["score"], 3) if i["score"] is not None else "db")
                              for i in items]

        # 3. GUARD - cannot hallucinate if the LLM is never called
        if not items:
            who = "HR" if role == "employee" else "Customer Support"
            msg = ("I couldn't find this in the company documents or in your records, so I won't guess. "
                   f"Please contact {who} to confirm.")
            return self._finish(history, question, Result(msg, "LOW", 0.0, False, [], debug))

        # 4. GENERATE
        context = build_context(items, notes)
        out = generate(self.answerer, role, msgs, context, q)
        if out is None:
            return self._finish(history, question, Result(
                "Sorry, I couldn't produce a reliable answer. Please rephrase the question.",
                "LOW", 0.0, False, [], debug))

        cited = [it for it in items if it["id"] in set(out.cited_ids)]
        if out.found and not cited:
            cited = items  # model forgot to list ids; show everything it saw

        # 5. SCORE
        if out.found:
            confidence, score = score_confidence(cited, out.llm_confidence)
        else:
            confidence, score, cited = "LOW", 0.0, []

        sources = [{"n": it["id"], "label": it["label"], "snippet": it["text"][:300],
                    "score": it["score"]} for it in cited]
        return self._finish(history, question, Result(out.answer, confidence, score, out.found, sources, debug))

    @staticmethod
    def _finish(history, question: str, result: Result) -> Result:
        remember(history, question, result.answer)  # 6. REMEMBER
        return result
