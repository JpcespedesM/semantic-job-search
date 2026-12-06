from datetime import datetime
from pathlib import Path
from typing import Literal

from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from job_search.config import (
    CV_MAX_DISTANCE,
    GENERATION_MODEL,
    MAX_RESULTS,
    PROMPT_VERSION,
    PROMPTS_DIR,
    RESULTS_DIR,
)
from job_search.db import find_nearest
from job_search.embeddings import embed_query, get_gemini_client
from job_search.loader import load_cv


class OfferEvaluation(BaseModel):
    reasoning: str
    matching_skills: list[str]
    missing_skills: list[str]
    blocking_requirements: list[str]
    verdict: Literal["fits", "partial", "doesnt_fit"]


class OfferMatch(BaseModel):
    source: str
    distance: float
    evaluation: OfferEvaluation | None = None
    error: str | None = None


class MatchRun(BaseModel):
    prompt_version: str
    model: str
    created_at: datetime
    matches: list[OfferMatch]


def match_cv(cv_text: str, max_results: int = MAX_RESULTS, max_distance: float = CV_MAX_DISTANCE) -> list[dict]:
    cv_embedding = embed_query(cv_text)
    return find_nearest(cv_embedding, max_distance, max_results)


def evaluate_offer(cv_text: str, offer: dict) -> OfferEvaluation:
    instructions = (PROMPTS_DIR / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")
    client = get_gemini_client()
    response = client.models.generate_content(
        model=GENERATION_MODEL,
        contents=f"CV:\n{cv_text}\n\nJOB POSTING:\n{offer['content']}",
        config=types.GenerateContentConfig(
            system_instruction=instructions,
            response_mime_type="application/json",
            response_schema=OfferEvaluation,
        ),
    )
    return OfferEvaluation.model_validate_json(response.text)


def evaluate_cv(max_results: int = MAX_RESULTS) -> MatchRun:
    created_at = datetime.now()
    cv_text = load_cv()
    offers = match_cv(cv_text, max_results)
    matches = []
    quota_error = None
    for offer in offers:
        match = OfferMatch(source=offer["source"], distance=offer["distance"])
        if quota_error:
            match.error = f"Skipped after quota error: {quota_error}"
        else:
            try:
                match.evaluation = evaluate_offer(cv_text, offer)
            except errors.APIError as error:
                match.error = f"{error.code} {error.status}: {error.message}"
                if error.code == 429:
                    quota_error = match.error
            except ValidationError as error:
                match.error = f"Invalid model response: {error}"
        matches.append(match)
    return MatchRun(prompt_version=PROMPT_VERSION, model=GENERATION_MODEL, created_at=created_at, matches=matches)


def save_run(run: MatchRun) -> Path:
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"{run.prompt_version}_{run.created_at:%Y-%m-%d_%H-%M}.json"
    path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
    return path


if __name__ == "__main__":
    run = evaluate_cv()
    path = save_run(run)

    if not run.matches:
        print("No relevant offers found.")

    for rank, match in enumerate(run.matches, start=1):
        evaluation = match.evaluation
        if evaluation is None:
            print(f"#{rank}  {match.source}  distance={match.distance:.4f}  ERROR")
            print(f"  {match.error}")
            print("-" * 60)
            continue
        print(f"#{rank}  {match.source}  distance={match.distance:.4f}  verdict={evaluation.verdict}")
        print(f"  Matching: {', '.join(evaluation.matching_skills) or '-'}")
        print(f"  Missing:  {', '.join(evaluation.missing_skills) or '-'}")
        print(f"  Blocking: {', '.join(evaluation.blocking_requirements) or '-'}")
        print(f"  {evaluation.reasoning}")
        print("-" * 60)

    failed = sum(match.evaluation is None for match in run.matches)
    if failed:
        print(f"{failed} of {len(run.matches)} offers could not be evaluated.")
    print(f"Results saved to {path}")
