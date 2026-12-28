from rag_dedektifi.dataset import Dataset, Passage, Query
from rag_dedektifi.diagnosis import BELOW, NEIGHBOUR, UNKNOWN, WORDS, diagnose, diagnosis_section

TEXTS = {f"p{n}": f"dolgu metni {n}" for n in range(40)} | {"p30": "Ateş düşürmek için ılık duş"}


class Fixed:
    def __init__(self, ranking):
        self.ranking = ranking

    def search(self, text, limit=10):
        return [(i, 1.0) for i in self.ranking[:limit]]


def reason(ranking, text="Ateş düşürmek için duş alınır mı?"):
    query = Query("q", text, "kesif", "onayli")
    corpus = {i: Passage(i, "", t) for i, t in TEXTS.items()}
    dataset = Dataset(corpus, {"q": query}, {"q": frozenset({"p30"})})
    return diagnose(dataset, Fixed(ranking), [query])[0]


def test_reasons_follow_what_was_measured():
    others = [f"p{n}" for n in range(20)]
    assert reason([*others[:11], "p30"]).reason == BELOW
    assert reason([*others[:11], "p30"]).rank == 12
    # Sıra bilinen tek kesin ölçüm: komşusu ilk 5'te olsa da önce o söylenir.
    assert reason(["p29", *others[:9], "p30"]).reason == BELOW
    assert reason(["p31", *others]).reason == NEIGHBOUR
    assert reason([*others[:6], "p31"]).reason == UNKNOWN  # komşu ilk 5'te değil
    assert reason(others).reason == UNKNOWN
    assert reason(others, "Hararet nasıl geçer?").reason == WORDS


def test_section_counts_and_admits_what_it_does_not_know():
    others = [f"p{n}" for n in range(20)]
    text = "\n".join(diagnosis_section([reason([*others[:11], "p30"]), reason(others)], 30))
    assert "30 sorunun 2 tanesinde" in text and "12. sırada" in text
    assert "neden belirlenemedi | 1 |" in text and "denenmedi" in text
    assert "en çok" not in text
    assert diagnosis_section([], 30) == []


def test_search_that_ignores_the_limit_is_pointed_out():
    assert "en çok 5 sonuç" in "\n".join(diagnosis_section([reason(["p1"] * 5)], 30))
