import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from job_search.loader import load_offers

load_dotenv()

gemini_api_key = os.getenv("GEMINI_API_KEY")
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY environment variable is not set.")

client = genai.Client(api_key=gemini_api_key)

offers = load_offers("data/offers")

result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=offers,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT", output_dimensionality=768)
)

print(result.embeddings)