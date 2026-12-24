import pytest

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import Dataset, Passage, Query
from rag_dedektifi.fixes import with_fixes
from rag_dedektifi.lab import Lab
from rag_dedektifi.text import tokens_plain

TEXTS = {
    "yanik": "yanık bölgeyi soğuk suyla soğutun",
    "kanama": "kanayan yere temiz bezle bastırın",
    "sok": "şok pozisyonu verin bacakları kaldırın",
    "bilek": "burkulan bileği bandajla sarın",
}
QUESTIONS = {
    "s1": ("yanık bölgeyi soğutun", "yanik"),
    "s2": ("kanayan yere bastırın", "kanama"),
    "s3": ("bacakları kaldırın", "sok"),
    "s4": ("burkulan bileği sarın", "bilek"),
    "s5": ("deprem çantası", "sok"),  # temiz hali de bulunamaz
}


@pytest.fixture
def dataset():
    corpus = {i: Passage(i, "Konu", text) for i, text in TEXTS.items()}
    queries = {i: Query(i, text, "kesif", "onayli") for i, (text, _) in QUESTIONS.items()}
    queries["t1"] = Query("t1", "yanık bölgeyi soğutun", "test", "onayli")
    qrels = {i: frozenset({doc}) for i, (_, doc) in QUESTIONS.items()}
    return Dataset(corpus, queries, {**qrels, "t1": frozenset({"yanik"})})


@pytest.fixture
def make_lab(dataset):
    """Türkçe harfleri tanımayan, bu yüzden "ascii" ile bozulan basit bir arama kurar."""

    def make(budget=1000, **options):
        def build(fixes):
            return with_fixes(dataset.corpus, lambda c: BM25(c, tokens_plain), fixes)

        return Lab(dataset, build, "kesif", budget, seed=1, **options)

    return make
