import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768
OFFERS_DIR = Path(__file__).resolve().parent.parent / "data" / "offers"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")