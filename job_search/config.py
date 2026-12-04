import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768
OFFERS_DIR = os.path.join(os.path.dirname(__file__), "data/offers")

def get_gemini_client() -> genai.Client:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client(api_key=gemini_api_key)
    return client

# TODO:
# - call load_dotenv() once, here
# - read and validate GEMINI_API_KEY (move it out of index.py)
# - read POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, POSTGRES_PORT
# - define constants:
#     EMBEDDING_MODEL = "gemini-embedding-001"
#     EMBEDDING_DIM = 768   # must match vector(768) in db/init/01_schema.sql
#     OFFERS_DIR = path to data/offers, built from this file's location
