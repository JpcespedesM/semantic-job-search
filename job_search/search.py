from job_search.config import MAX_DISTANCE, MAX_RESULTS
from job_search.db import find_nearest
from job_search.embeddings import embed_query
import sys
import warnings


def search(query: str, max_results: int = MAX_RESULTS, max_distance: float = MAX_DISTANCE) -> list[dict]:
    query_embedding = embed_query(query)
    # Ask for one extra row to detect when more offers passed the threshold than the cap allows.
    results = find_nearest(query_embedding, max_distance, max_results + 1)
    if len(results) > max_results:
        warnings.warn(f"More than {max_results} offers passed the threshold; extra ones were dropped.")
    return results[:max_results]


if __name__ == "__main__":

    if len(sys.argv) < 2:
        sys.exit('Usage: python -m job_search.search "your query"')

    query = " ".join(sys.argv[1:])
    results = search(query)

    if not results:
        print("No relevant offers found.")

    for rank, offer in enumerate(results, start=1):
        print(f"#{rank}  {offer['source']}  id={offer['id']}  distance={offer['distance']:.4f}")
        print(offer["content"])
        print("-" * 60)
