import pytest

from rag_dedektifi.failure import first_relevant_rank, is_failure


def test_first_relevant_rank_uses_the_best_match():
    assert first_relevant_rank(["a", "b", "c"], {"c", "b"}) == 2
    assert first_relevant_rank(["a"], {"b"}) is None
    assert first_relevant_rank([], {"b"}) is None


@pytest.mark.parametrize(
    ("clean", "variant", "expected"),
    [
        (1, 6, True),
        (5, None, True),
        (1, 5, False),
        (6, None, False),
        (None, None, False),
    ],
)
def test_failure_needs_a_clean_hit_and_a_variant_miss(clean, variant, expected):
    assert is_failure(clean, variant) is expected
