import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768
#Cosine distance cutoff for search results; calibrated on 10 queries (relevant top-1 <= 0.29, irrelevant >= 0.40).
MAX_DISTANCE = 0.36
OFFERS_DIR = Path(__file__).resolve().parent.parent / "data" / "offers"
QUERIES_DIR = Path(__file__).resolve().parent.parent / "db" / "queries"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

POSTGRES_HOST = "127.0.0.1"
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_DB = os.getenv("POSTGRES_DB")
