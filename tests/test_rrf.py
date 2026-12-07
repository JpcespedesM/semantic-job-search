import pytest

from job_search.search import rrf_fuse


def offer(offer_id: int) -> dict:
    return {"id": offer_id, "source": f"oferta_{offer_id}.txt", "content": ""}


def by_id(results: list[dict]) -> dict[int, dict]:
    return {row["id"]: row for row in results}


def test_offer_in_both_lists_adds_both_scores():
    semantic = [offer(1), offer(2), offer(3)]
    keyword = [offer(4), offer(5), offer(1)]

    fused = rrf_fuse(semantic, keyword, k=60)

    assert fused[0]["id"] == 1
    assert fused[0]["score"] == pytest.approx(1 / 61 + 1 / 63)
    assert fused[0]["semantic_position"] == 1
    assert fused[0]["keyword_position"] == 3


def test_offer_in_one_list_only_gets_one_score():
    semantic = [offer(1), offer(2)]
    keyword = [offer(1), offer(3)]

    fused = by_id(rrf_fuse(semantic, keyword, k=60))

    assert fused[3]["score"] == pytest.approx(1 / 62)
    assert fused[3]["semantic_position"] is None
    assert fused[3]["keyword_position"] == 2


def test_empty_keyword_list_keeps_semantic_order():
    semantic = [offer(3), offer(1), offer(2)]

    fused = rrf_fuse(semantic, [], k=60)

    assert [row["id"] for row in fused] == [3, 1, 2]
    assert all(row["keyword_position"] is None for row in fused)
