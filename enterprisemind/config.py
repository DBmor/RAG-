"""Central settings. Everything tunable lives here (or in .env)."""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Gemini (langchain-google-genai reads GOOGLE_API_KEY from the environment) ---
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gemini-2.5-flash")
EMBED_MODEL = os.getenv("EMBED_MODEL", "models/gemini-embedding-001")

# --- ChromaDB ---
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_db")
COLLECTION = "enterprisemind"
DOCS_DIR = os.getenv("DOCS_DIR", "documents")

# --- PostgreSQL (schema "technova" comes from technova_enterprisemind.sql) ---
PG = dict(
    host=os.getenv("PG_HOST", "localhost"),
    port=int(os.getenv("PG_PORT", "5432")),
    dbname=os.getenv("PG_DB", "enterprisemind"),
    user=os.getenv("PG_USER", "postgres"),
    password=os.getenv("PG_PASSWORD", ""),
)

# --- Retrieval / anti-hallucination knobs ---
TOP_K = 5
MIN_RELEVANCE = float(os.getenv("MIN_RELEVANCE", "0.45"))  # below this a chunk is ignored
HIGH_RELEVANCE = float(os.getenv("HIGH_RELEVANCE", "0.70"))  # avg score of cited chunks for HIGH
MEDIUM_RELEVANCE = float(os.getenv("MEDIUM_RELEVANCE", "0.55"))
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150

# --- Conversational memory ---
HISTORY_WINDOW = 6  # last 6 messages (= 3 question/answer turns) are sent to the LLM

# --- Policy comparison default when the user says "what changed" without years ---
COMPARE_DEFAULT_VERSIONS = ["2025", "2026"]

# --- Folder -> (department, access_classification) for the documents/ tree ---
FOLDER_RULES = {
    "HR": ("HR", "Internal"),
    "Customer_Support": ("Customer Support", "Public"),
    "Compliance": ("Compliance", "Internal"),
    "Operations": ("Operations", "Internal"),
    "Uploaded": ("General", "Internal"),
}
DEFAULT_RULE = ("General", "Internal")  # unknown folder -> safest option
