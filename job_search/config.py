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