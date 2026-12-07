import argparse
import warnings

from job_search.config import HYBRID_CANDIDATES, MAX_DISTANCE, MAX_RESULTS, RRF_K
from job_search.db import find_by_keywords, find_nearest
from job_search.embeddings import embed_query


def search(query: str, max_results: int = MAX_RESULTS, max_distance: float = MAX_DISTANCE) -> list[dict]:
    query_embedding = embed_query(query)
    # Ask for one extra row to detect when more offers passed the threshold than the cap allows.
    results = find_nearest(query_embedding, max_distance, max_results + 1)
    if len(results) > max_results:
        warnings.warn(f"More than {max_results} offers passed the threshold; extra ones were dropped.")
    return results[:max_results]


def keyword_search(query: str, max_results: int = MAX_RESULTS) -> list[dict]:
    return find_by_keywords(query, max_results)


def rrf_fuse(semantic: list[dict], keyword: list[dict], k: int = RRF_K) -> list[dict]:
    fused = {}
    for name, results in (("semantic", semantic), ("keyword", keyword)):
        for position, row in enumerate(results, start=1):
            entry = fused.setdefault(row["id"], {
                "id": row["id"],
                "source": row["source"],
                "content": row["content"],
                "score": 0.0,
                "semantic_position": None,
                "keyword_position": None,
            })
            entry["score"] += 1 / (k + position)
            entry[f"{name}_position"] = position
    return sorted(fused.values(), key=lambda row: (-row["score"], row["id"]))


def hybrid_search(query: str, max_results: int = MAX_RESULTS, max_distance: float = MAX_DISTANCE) -> list[dict]:
    semantic = find_nearest(embed_query(query), max_distance, HYBRID_CANDIDATES)
    keyword = find_by_keywords(query, HYBRID_CANDIDATES)
    return rrf_fuse(semantic, keyword)[:max_results]


def _format_position(position: int | None) -> str:
    return f"#{position}" if position else "-"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search job offers.")
    parser.add_argument("query", nargs="+", help="search text")
    parser.add_argument("--mode", choices=["hybrid", "semantic", "keyword"], default="hybrid")
    args = parser.parse_args()

    query = " ".join(args.query)
    if args.mode == "hybrid":
        results = hybrid_search(query)
    elif args.mode == "semantic":
        results = search(query)
    else:
        results = keyword_search(query)

    if not results:
        print("No relevant offers found.")

    for rank, offer in enumerate(results, start=1):
        if args.mode == "hybrid":
            detail = (
                f"score={offer['score']:.4f}  "
                f"sem={_format_position(offer['semantic_position'])}  "
                f"kw={_format_position(offer['keyword_position'])}"
            )
        elif args.mode == "semantic":
            detail = f"distance={offer['distance']:.4f}"
        else:
            detail = f"rank={offer['rank']:.4f}"
        print(f"#{rank}  {offer['source']}  id={offer['id']}  {detail}")
        print(offer["content"])
        print("-" * 60)
