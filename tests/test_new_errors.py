import sys
from pathlib import Path

import pytest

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
def test_repairs(script, kind, text, expected):
    for step in script.adimlar(kind, TEXTS):
        text = step(text)
    assert text == expected


def test_distance_counts_swapped_neighbours_once(script):
    assert script.uzaklik("yanik", "yaink") == 1
    assert script.uzaklik("basvuru", "bsavruu") == 2
    assert script.uzaklik("ev", "evler") == 3


def test_distortions_are_repeatable_and_keep_the_first_letter(script):
    from rag_dedektifi.dataset import Query

    query = Query("q", "Herkes yanık için ne kadar sürede başvurabilir?", "kesif", "onayli")
    for kind in script.BOZULMALAR:
        texts = [script.boz(query, kind, set(), seed) for seed in range(8)]
        assert texts == [script.boz(query, kind, set(), seed) for seed in range(8)]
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
