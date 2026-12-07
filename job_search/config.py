import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768
GENERATION_MODEL = "gemini-3.8-flash"
PROMPT_VERSION = "evaluate_offer_v3"
MAX_DISTANCE = 0.36
MAX_RESULTS = 5
CV_MAX_DISTANCE = 0.43
RRF_K = 60  
HYBRID_CANDIDATES = 20
OFFERS_DIR = Path(__file__).resolve().parent.parent / "data" / "offers"
CV_DIR = Path(__file__).resolve().parent.parent / "data" / "private"
QUERIES_DIR = Path(__file__).resolve().parent.parent / "db" / "queries"
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

POSTGRES_HOST = "127.0.0.1"
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_DB = os.getenv("POSTGRES_DB")
