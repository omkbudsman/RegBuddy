"""Unit tests for hybrid retrieval helpers."""

from app.services.device_match import blend_text_similarity
from app.services.retrieval.hybrid import embed_text


def test_hash_embed_normalized():
    a = embed_text("cardiac monitoring software")
    b = embed_text("cardiac monitoring software")
    assert len(a) == 384
    assert abs(sum(x * x for x in a) - 1.0) < 0.01
    assert a == b


def test_blend_text_similarity_bounds():
    score = blend_text_similarity(0.8, 0.4)
    assert 0.0 <= score <= 1.0
