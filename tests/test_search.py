import math

import pytest

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import Dataset, Passage, Query
from rag_dedektifi.evaluation import evaluate
from rag_dedektifi.metrics import (
    hit_at,
    ndcg_at,
    recall_at,
    reciprocal_rank_at,
    wilson_interval,
)
from rag_dedektifi.text import tokens_folded, tokens_plain, tokens_turkish


def corpus(**texts):
    return {name: Passage(name, "", text) for name, text in texts.items()}


def test_turkish_casing_and_folding():
    assert tokens_turkish("İLK KIRIĞI") == ["ilk", "kırığı"]
    assert tokens_plain("İLK") != ["ilk"]
    assert tokens_folded("KIRIĞI kırığı kirigi") == ["kirigi"] * 3
    assert tokens_folded("I\u0307LK g\u0306") == ["ilk", "g"]  # ayrık aksanlı yazım


def test_bm25_score_matches_hand_calculation():
    # N=2, df=1, bütün uzunluklar ortalamaya eşit: puan = ln(1 + 1.5/1.5) * 1 = ln 2
    engine = BM25(corpus(a="yanık su", b="kırık kol"), tokens_folded)
    [(passage_id, score)] = engine.search("yanık")
    assert passage_id == "a"
    assert score == pytest.approx(math.log(2))


def test_bm25_omits_unmatched_and_breaks_ties_by_id():
    engine = BM25(corpus(b="su", a="su", c="kol"), tokens_folded)
    assert [passage_id for passage_id, _ in engine.search("su")] == ["a", "b"]
    assert engine.search("deprem") == []
    assert engine.search("?!") == []
    assert len(engine.search("su", limit=1)) == 1


def test_metrics_match_hand_calculation():
    ranking, relevant = ["x", "a", "y", "b"], {"a", "b"}
    assert hit_at(ranking, relevant, 1) == 0
    assert hit_at(ranking, relevant, 2) == 1
    assert recall_at(ranking, relevant, 2) == 0.5
    assert reciprocal_rank_at(ranking, relevant, 10) == 0.5
    assert reciprocal_rank_at(ranking, relevant, 1) == 0
    expected = (1 / math.log2(3) + 1 / math.log2(5)) / (1 + 1 / math.log2(3))
    assert ndcg_at(ranking, relevant, 10) == pytest.approx(expected)
    assert ndcg_at(["a", "b"], relevant, 10) == pytest.approx(1)
    assert ndcg_at([], relevant, 10) == recall_at([], relevant, 5) == 0


def test_wilson_interval_matches_published_values():
    # Newcombe (1998), Tablo I: 81/263 için 0,2553-0,3662 ve 0/20 için 0-0,1611.
    assert wilson_interval(81, 263) == pytest.approx((0.2553, 0.3662), abs=1e-4)
    assert wilson_interval(0, 20) == pytest.approx((0, 0.1611), abs=1e-4)


def test_evaluate_uses_only_the_requested_split_and_skips_rejected():
    queries = {
        "s1": Query("s1", "su", "kesif", "onayli"),
        "s2": Query("s2", "deprem", "kesif", "kontrol_edildi"),
        "s3": Query("s3", "su", "kesif", "reddedildi"),
        "s4": Query("s4", "su", "test", "onayli"),
    }
    data = Dataset(corpus(a="su", b="kol"), queries, dict.fromkeys(queries, frozenset({"a"})))
    engine = BM25(data.corpus, tokens_folded)
    report = evaluate(data, engine, "kesif")
    assert report["soru_sayisi"] == 2
    assert report["metrikler"]["Bulma@5"] == 0.5
    assert report["gecici"] is True
    assert evaluate(data, engine, "test")["gecici"] is False
