# EnterpriseMind AI - 2-hour plan, memory design, master prompt

## What we are building (5 decided features only)
1. Multi-document upload (PDF -> Chroma, with metadata)
2. Source citations with page numbers
3. Conversational memory
4. Policy comparison (2025 vs 2026)
5. Confidence + missing-answer handling

Stack: Python, LangChain, Gemini (chat + embeddings), ChromaDB (document vectors), PostgreSQL (live records), Streamlit (UI).

## Project structure (modular - one job per file)
```
enterprisemind/
├── app.py              UI only (Streamlit)
├── run_ingest.py       CLI: index documents/ folder
├── pipeline.py         orchestrator: the 6 steps in order
├── config.py           all settings
├── core/
│   ├── llm.py          Gemini chat + embeddings (only place that creates them)
│   └── schemas.py      Analysis, GroundedAnswer, Result
├── ingestion/
│   ├── metadata.py     title / version / effective date / folder -> access rules
│   └── indexer.py      PDF -> chunks -> Chroma
├── retrieval/
│   ├── vector_store.py Chroma store, role + version filters, threshold search
│   └── sql_store.py    fixed PostgreSQL queries scoped to the logged-in user
├── memory/
│   └── chat_memory.py  windowed chat history
└── chains/
    ├── prompts.py      all prompts
    ├── analyzer.py     step 1: rewrite follow-up + route
    ├── comparison.py   which policy versions to compare
    ├── answerer.py     step 4: grounded answer + citations
    └── confidence.py   step 5: confidence rating
```
Add a new data source = a new file in `retrieval/`. Change wording = `chains/prompts.py`. Swap the model = `core/llm.py`.

## Architecture in one picture
```
Question
  -> ANALYZE (Gemini, structured output): standalone question + route + db_intent   <- memory lives here
  -> route = documents  -> ChromaDB (role filter, version filter, score threshold)
     route = database   -> PostgreSQL fixed queries scoped to logged-in user id
     route = both       -> both
  -> nothing relevant?  -> refuse, NO LLM call                                       <- hallucination guard 1
  -> GENERATE (Gemini, structured output): answer + [n] citations + found + confidence  <- guard 2
  -> confidence = retrieval score capped by LLM rating                               <- guard 3
  -> save turn to chat history
```

## Memory: what to use and how
- **Conversation memory = LangChain `InMemoryChatMessageHistory`, trimmed to the last 6 messages** (3 turns). Kept in the Streamlit session, one per logged-in user.
- **Not ChromaDB.** Chroma stores company knowledge. Chat history is short, ordered and per-user, so a plain message list is right.
- **How it works with retrieval:** a follow-up like "what about 2025?" is useless as a search query. The ANALYZE step reads the history and rewrites it into a standalone question ("What is the annual leave in the 2025 leave policy?"). That rewritten question is what gets embedded and searched. History is also passed to the answer step, but the prompt forbids using it as a source of facts.
- **Production upgrade (say it in the interview, don't build it today):** store the same messages in a PostgreSQL `chat_messages` table so memory survives restarts.

## Hallucination control (5 layers)
1. **Relevance threshold** (`MIN_RELEVANCE`): weak chunks are dropped. If nothing is left, the app refuses without calling Gemini at all.
2. **Grounded prompt:** answer only from numbered context, cite `[n]` after every fact, never invent numbers/dates/IDs.
3. **Structured output:** Gemini must return `found`, `cited_ids`, `llm_confidence`. `found=false` becomes a clean "not found".
4. **Confidence score:** average similarity of the cited chunks (HIGH/MEDIUM/LOW), capped by the LLM's own rating. LOW shows a warning.
5. **Security by design:** the LLM never writes SQL. It only picks an intent; fixed parameterized queries run with the `customer_id` / `employee_id` from the login session. Customers only see `Public` documents.

## Policy comparison
Chunk metadata has `document_version` (year from the file name). If the question has two years, or "changed/difference/compare" plus "leave/policy", the app searches each version separately (metadata filter), then Gemini compares OLD vs NEW with citations. If one version is missing, the prompt says so instead of guessing.

## Exact 2-hour plan
| Time | Step | Done when |
|---|---|---|
| 0:00-0:15 | Create venv, `pip install -r requirements.txt`, copy `.env.example` to `.env`, add Gemini key | `python -c "import langchain_chroma"` works |
| 0:15-0:30 | `CREATE DATABASE enterprisemind;` then run the SQL file with psql | 10 rows in orders/tickets/customers/employees |
| 0:30-0:45 | Put the 8 PDFs in `documents/HR` and `documents/Customer_Support`, run `python run_ingest.py` | ~chunk counts printed for 8 files |
| 0:45-1:00 | Test retrieval: run the app, open "Pipeline details" after a question, read the similarity scores | Correct chunks come back with correct page numbers |
| 1:00-1:20 | Tune `MIN_RELEVANCE`, `HIGH_RELEVANCE`, `MEDIUM_RELEVANCE` in `.env`/`config.py` from the scores you saw | In-scope questions are not refused, off-topic ones are |
| 1:20-1:40 | Run the 10-question test set below (as customer and as employee) | All behave as expected |
| 1:40-2:00 | Practise the 30-second explanation, screenshot a good run | You can explain every file |

## Test set
Employee (EMP002): "How many annual leaves are available?" - "What changed between 2025 and 2026 leave policies?" - "What about sick leave?" (follow-up, tests memory) - "Can employees work remotely?" - "What is the CEO's salary?" (must refuse)
Customer (CUS002): "What is the status of order ORD1002?" - "Where is my shipment?" - "What is the refund processing time?" - "What happens if a shipment is delayed?" - "Status of ORD1001?" (belongs to CUS001, must say not found) - "What is the leave policy?" (Internal, must refuse)

## 30-second interview explanation
"EnterpriseMind is a RAG assistant with two knowledge sources. Policies are PDFs chunked and embedded with Gemini into ChromaDB, with metadata for page, version and access level. Live records sit in PostgreSQL and are read through fixed, parameterized queries scoped to the logged-in user, so the LLM never writes SQL. Each question first goes through one LangChain step that rewrites follow-ups using the last few messages and picks a route. Answers must come from numbered context with citations; if retrieval is weak the app refuses before calling the model, and every answer carries a confidence rating."

## MASTER PROMPT (paste into your AI coding assistant to regenerate or extend the project)
```
Act as a senior AI engineer. Build "EnterpriseMind AI", a simple, intermediate-level RAG app for the fictional company TechNova Solutions. Do not add features beyond the list below. Keep the code readable, with few files and comments that explain WHY.

STACK: Python 3.11+, LangChain (langchain-core, langchain-community, langchain-text-splitters, langchain-chroma, langchain-google-genai), Gemini API (chat model gemini-2.5-flash, embeddings models/gemini-embedding-001), ChromaDB persistent (cosine space), PostgreSQL via psycopg2, Streamlit UI, python-dotenv. Settings only in config.py / .env.

FILES (modular, one job per file): config.py, app.py (UI only), run_ingest.py (CLI), pipeline.py (orchestrator of the 6 steps), core/{llm.py,schemas.py}, ingestion/{metadata.py,indexer.py}, retrieval/{vector_store.py,sql_store.py}, memory/chat_memory.py, chains/{prompts.py,analyzer.py,comparison.py,answerer.py,confidence.py}, requirements.txt, .env.example. Every package has __init__.py.

DATA SOURCES
- PostgreSQL schema "technova" (file technova_enterprisemind.sql): employees, customers, products, orders, order_items, shipments, payments, support_tickets, views customer_order_overview and customer_ticket_overview.
- 8 PDFs under documents/HR (Internal) and documents/Customer_Support (Public).

FEATURES (only these)
1. Multi-document upload: Streamlit multi-file PDF uploader for employees; PyPDFLoader -> RecursiveCharacterTextSplitter(900/150) -> Chroma. Metadata per chunk: source_file, doc_title, page (1-based), department, access_classification (Public/Internal), document_version (year in filename else "1.0"), effective_date. Deterministic ids so re-ingesting a file replaces its chunks.
2. Citations: context items are numbered [1], [2]...; the model cites [n] after every fact; UI shows an expandable Sources list with document title, version, page number and snippet.
3. Conversational memory: LangChain InMemoryChatMessageHistory per logged-in user, last 6 messages only. One "analyze" call (structured output) rewrites the latest question into a standalone question using the history and chooses route (documents/database/both) and db_intent (orders/tickets/leave_balance/none). The standalone question is what gets embedded and searched.
4. Policy comparison: if the question has two years, or compare/changed/difference with leave/policy, retrieve separately per document_version using a Chroma metadata filter, then answer OLD vs NEW grouped by topic with citations; say explicitly if a version has no excerpts.
5. Confidence and missing-answer handling: drop chunks below MIN_RELEVANCE; if no context remains, refuse WITHOUT calling the LLM. Otherwise the answer step returns structured output {answer, found, cited_ids, llm_confidence}. Final confidence = retrieval score of cited chunks (HIGH/MEDIUM/LOW thresholds) capped by llm_confidence; database rows count as HIGH. LOW shows a warning in the UI.

SECURITY RULES
- The LLM never writes SQL. Use fixed parameterized queries; user id comes from the login session, never from the question text.
- Customers: orders/tickets of their own customer_id only, and only access_classification = Public documents. Employees: their own leave balance and all documents.
- Orders/tickets of other customers must return "not found", never reveal existence.

ANSWER PROMPT RULES: answer only from numbered context; cite [n] after every factual sentence; never invent numbers, dates, IDs; if absent set found=false and say so; chat history is only for resolving references; be concise.

UI: sidebar demo login (role + user), clear-conversation button, chunk counter, employee-only uploader (department + access selectors), chat with confidence badge, sources expander, and a "Pipeline details" expander showing route, standalone question and similarity scores.

DELIVER: full code, run instructions (create DB, run SQL, python ingest.py, streamlit run app.py), and a 10-question test checklist. Ask me before adding anything not listed.
```
