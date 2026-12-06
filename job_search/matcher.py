from job_search.config import CV_MAX_DISTANCE, MAX_RESULTS
from job_search.db import find_nearest
from job_search.embeddings import embed_query
from job_search.loader import load_cv


def match_cv(max_results: int = MAX_RESULTS, max_distance: float = CV_MAX_DISTANCE) -> list[dict]:
    cv_embedding = embed_query(load_cv())
    return find_nearest(cv_embedding, max_distance, max_results)
