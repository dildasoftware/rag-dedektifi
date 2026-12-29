import random
import re
import sys
from pathlib import Path

import pytest

from rag_dedektifi.dataset import Passage, Query
from rag_dedektifi.fixes import TARGETED_FIX_FOR, _distance, with_query_fixes
from rag_dedektifi.variations import COMPONENTS, EXTRA_COMPONENTS, combine, doubled

BETIKLER = Path(__file__).parents[1] / "betikler"
TEXTS = [
    "Yanık olan yere ne yapılır? Yanık soğuk su altında tutulur, saat başı bakılır.",
    "Herkes hangi şehirde olduğunu bir kaza anında söylemeli.",
    "Birçok kişi başvurusu için başvurabilir. Başvuru ücretsizdir.",
]


@pytest.fixture
def script(monkeypatch):
    if not BETIKLER.exists():
        pytest.skip("betikler/ yalnızca depoda var")
    monkeypatch.syspath_prepend(str(BETIKLER))
    import yeni_hatalar

    yield yeni_hatalar
    for name in ("yeni_hatalar", "soru_yakinligi", "soru_denetle"):
        sys.modules.pop(name, None)


@pytest.mark.parametrize(
    ("kind", "text", "expected"),
    [
        ("uzayan_harf", "yanııık", "yanık"),
        ("uzayan_harf", "SAAAT", "SAAT"),
        ("uzayan_harf", "III. Selim www VIII", "III. Selim www VIII"),
        ("ayri_yazma", "her kes baş vuru", "herkes başvuru"),
        ("ayri_yazma", "bir çok kaza anında", "bir çok kaza anında"),  # iki yarısı da kelime
        ("kisa_kelime", "kza anında", "kaza anında"),
        ("kisa_kelime", "kaç var", "kaç var"),
        ("iki_harf", "bşavruu", "başvuru"),
        ("iki_harf", "bilgisayar", "bilgisayar"),
    ],
)
def test_repairs(kind, text, expected):
    corpus = {str(i): Passage(str(i), "", t) for i, t in enumerate(TEXTS)}
    seen = []
    engine = type("Spy", (), {"search": lambda self, query, limit=10: seen.append(query) or []})()
    with_query_fixes(corpus, engine, (TARGETED_FIX_FOR[kind],)).search(text)
    assert seen == [expected]


def test_distance_counts_swapped_neighbours_once():
    assert _distance("yanik", "yaink") == 1
    assert _distance("basvuru", "bsavruu") == 2
    assert _distance("ev", "evler") == 3


def test_distortions_are_repeatable_and_keep_the_first_letter():
    query = Query("q", "Herkes yanık için ne kadar sürede başvurabilir?", "kesif", "onayli")
    for kind in EXTRA_COMPONENTS:
        texts = [combine(query, (kind,), set(), seed) for seed in range(8)]
        assert texts == [combine(query, (kind,), set(), seed) for seed in range(8)]
        assert query.text not in texts
        assert all(text.startswith("H") for text in texts)


def test_decision_rules(script):
    good = [0.05, 0.04, 0.03, 0.06, 0.02, 0.07, 0.01, 0.08, 0.09]
    assert script.karar(good, 2, 3, 300).startswith("EKLENİR")
    assert script.karar(good[:7], 2, 3, 300).startswith("EKLENMEZ")  # yedi proje yetmez
    assert script.karar(good, 7, 9, 300).startswith("EKLENMEZ")
    assert script.karar(good, 3, 2, 300).startswith("EKLENMEZ")
    assert script.birlesik_karar([(0.1, 0.15)] * 7 + [(0.1, 0.1)] * 2).startswith("EKLENİR")
    assert script.birlesik_karar([(0.1, 0.15)] * 6 + [(0.1, 0.1)] * 3).startswith("EKLENMEZ")


def test_exam_components_are_unchanged():
    # Üçüncü sınav ve yöntem yarışları tam olarak bu 11 bozulmayla yapıldı.
    assert len(COMPONENTS) == 11 and COMPONENTS.keys().isdisjoint(EXTRA_COMPONENTS)
    assert TARGETED_FIX_FOR.keys() >= EXTRA_COMPONENTS.keys()


def test_search_limit_names_the_untried_extras(tmp_path):
    from rag_dedektifi.cli import main

    folder = tmp_path / "p"
    assert main(["demo", str(folder)]) == 0
    full = (folder / "dedektif/rapor.md").read_text(encoding="utf-8")
    assert "her kes" in full and "denenmeyen ek yazımlar" not in full
    assert main(["inspect", str(folder), "--max-searches", "380"]) == 0
    limited = (folder / "dedektif/rapor.md").read_text(encoding="utf-8")
    assert "Arama sınırı (380) dolduğu için" in limited


def test_doubled_letter_never_makes_a_triple_vowel():
    for seed in range(200):
        text = doubled("Saat kaçta açılıyor, yanığa ne sürülür?", random.Random(seed))
        assert len(text) == len("Saat kaçta açılıyor, yanığa ne sürülür?") + 1
        assert not re.search(r"([aeıioöuü])\1\1", text)


def test_spelling_repair_fixes_a_doubled_letter():
    corpus = {"1": Passage("1", "", TEXTS[0])}
    seen = []
    engine = type("Spy", (), {"search": lambda self, query, limit=10: seen.append(query) or []})()
    with_query_fixes(corpus, engine, (TARGETED_FIX_FOR["harf_ikilenme"],)).search("Yannık olan yer")
    assert seen == ["yanık olan yer"]
