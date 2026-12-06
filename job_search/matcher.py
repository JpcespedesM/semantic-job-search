from typing import Literal
from google.genai import types
from pydantic import BaseModel
from job_search.config import CV_MAX_DISTANCE, GENERATION_MODEL, MAX_RESULTS, PROMPTS_DIR
from job_search.db import find_nearest
from job_search.embeddings import embed_query, get_gemini_client
from job_search.loader import load_cv


class OfferEvaluation(BaseModel):
    verdict: Literal["fits", "partial", "doesnt_fit"]
    matching_skills: list[str]
    missing_skills: list[str]
    blocking_requirements: list[str]
    reasoning: str


def match_cv(cv_text: str, max_results: int = MAX_RESULTS, max_distance: float = CV_MAX_DISTANCE) -> list[dict]:
    cv_embedding = embed_query(cv_text)
    return find_nearest(cv_embedding, max_distance, max_results)


def evaluate_offer(cv_text: str, offer: dict) -> OfferEvaluation:
    instructions = (PROMPTS_DIR / "evaluate_offer.md").read_text(encoding="utf-8")
    client = get_gemini_client()
    response = client.models.generate_content(
        model=GENERATION_MODEL,
        contents=f"CV:\n{cv_text}\n\nJOB POSTING:\n{offer['content']}",
        config=types.GenerateContentConfig(
            system_instruction=instructions,
            response_mime_type="application/json",
            response_schema=OfferEvaluation,
            temperature=0,
        ),
    )
    return OfferEvaluation.model_validate_json(response.text)


def evaluate_cv(max_results: int = MAX_RESULTS) -> list[tuple[dict, OfferEvaluation]]:
    cv_text = load_cv()
    offers = match_cv(cv_text, max_results)
    return [(offer, evaluate_offer(cv_text, offer)) for offer in offers]


if __name__ == "__main__":
    results = evaluate_cv()

    if not results:
        print("No relevant offers found.")

    for rank, (offer, evaluation) in enumerate(results, start=1):
        print(f"#{rank}  {offer['source']}  distance={offer['distance']:.4f}  verdict={evaluation.verdict}")
        print(f"  Matching: {', '.join(evaluation.matching_skills) or '-'}")
        print(f"  Missing:  {', '.join(evaluation.missing_skills) or '-'}")
        print(f"  Blocking: {', '.join(evaluation.blocking_requirements) or '-'}")
        print(f"  {evaluation.reasoning}")
        print("-" * 60)
