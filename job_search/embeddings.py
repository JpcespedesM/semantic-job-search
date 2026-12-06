from google import genai
from google.genai import types
from job_search.config import EMBEDDING_DIM, EMBEDDING_MODEL, GEMINI_API_KEY

retry_options = types.HttpRetryOptions(
    attempts=6,
    initial_delay=1.0,
    exp_base=2.0,
    max_delay=30.0,
    jitter=1.0,
)

def get_gemini_client() -> genai.Client:
    gemini_api_key = GEMINI_API_KEY
    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client(
        api_key=gemini_api_key,
        http_options=types.HttpOptions(retry_options=retry_options),
    )
    return client

def embed_documents(texts: list[str]) -> list[list[float]]:
    client = get_gemini_client()
    result = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT", output_dimensionality=EMBEDDING_DIM)
    )
    values = [embedding.values for embedding in result.embeddings]
    return values

def embed_query(text: str) -> list[float]:
    client = get_gemini_client()
    result = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=[text],
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY", output_dimensionality=EMBEDDING_DIM)
    )
    return result.embeddings[0].values