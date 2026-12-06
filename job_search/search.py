from job_search.config import MAX_DISTANCE
from job_search.db import find_nearest
from job_search.embeddings import embed_query
import sys


def search(query: str, k: int = 3, max_distance: float = MAX_DISTANCE) -> list[tuple]:
    query_embedding = embed_query(query)
    results = find_nearest(query_embedding, k)
    return [result for result in results if result[3] <= max_distance]


if __name__ == "__main__":

    if len(sys.argv) < 2:
        sys.exit('Usage: python -m job_search.search "your query"')

    query = " ".join(sys.argv[1:])
    results = search(query)

    if not results:
        print("No encontré ofertas relevantes")

    for rank, (offer_id, source, content, distance) in enumerate(results, start=1):
        print(f"#{rank}  {source}  id={offer_id}  distance={distance:.4f}")
        print(content)
        print("-" * 60)
