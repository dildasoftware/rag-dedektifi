import importlib.util
import sys
from pathlib import Path

import pytest

from rag_dedektifi.dataset import Passage
from rag_dedektifi.fixes import WordSplitter, with_query_fixes

TEXTS = [
    "Hangi şehirde kayıt açılır? Kayıt ücreti her şehirde aynıdır.",
    "Taşıtın plakası sökülmez.",
]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("hangişehirde kayıt açılır?", "hangi şehirde kayıt açılır?"),
        ("Plakası sökülürmü?", "Plakası sökülürmü?"),  # "sökülür" belgelerde yok: dokunma
        ("kayıtücreti", "kayıt ücreti"),
        ("KAYITÜCRETİ", "KAYIT ÜCRETİ"),
        ("kayitucreti", "kayit ucreti"),  # Türkçe harf eksikliği ayrı düzeltmenin işi
        ("plakasımı", "plakası mı"),
        ("şehirde kayıt ücreti", "şehirde kayıt ücreti"),
        ("bilinmeyenkelime 2024'te", "bilinmeyenkelime 2024'te"),
    ],
)
def test_only_unknown_words_with_two_known_halves_are_split(text, expected):
    assert WordSplitter(TEXTS)(text) == expected


def test_fix_changes_only_the_query():
    class Spy:
        def search(self, query, limit=10):
            self.query = query
            return []

    spy = Spy()
    corpus = {str(i): Passage(str(i), "", text) for i, text in enumerate(TEXTS)}
    with_query_fixes(corpus, spy, ("bitisik_ayirma", "yazim_duzeltme")).search("kayitucreti")
    assert spy.query == "kayıt ücreti"  # önce ayırır, sonra harfleri düzeltir


def test_decision_rule(monkeypatch):
    folder = Path(__file__).parents[1] / "betikler"
    if not folder.exists():
        pytest.skip("betikler/ yalnızca depoda var")
    monkeypatch.syspath_prepend(str(folder))
    spec = importlib.util.spec_from_file_location("b", folder / "bitisik_deneyi.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    good = [0.05, 0.04, 0.03, 0.06, 0.02, 0.07, 0.01]
    assert script.karar(good, 2, 3, 300).startswith("EKLENİR")
    assert script.karar(good, 7, 9, 300).startswith("EKLENMEZ")  # çok zarar
    assert script.karar(good, 3, 2, 300).startswith("EKLENMEZ")  # düzgün yazımda eksi
    assert script.karar([*good[:5], -0.08, -0.09], 0, 0, 300).startswith("EKLENMEZ")
    for name in ("soru_yakinligi", "soru_denetle"):
        sys.modules.pop(name, None)


def test_inspect_offers_splitting_only_when_joined_words_lose_questions(tmp_path):
    import json

    from rag_dedektifi.cli import main

    folder = tmp_path / "dedektif"
    folder.mkdir()
    nouns = "kayıt iade ücret kart salon dolap masa yazıcı tarayıcı bahçe kafe otopark".split()
    texts = {
        f"p{i}": f"{a} {b}"
        for i, (a, b) in enumerate(zip(nouns * 3, nouns[1:] * 4, strict=False))
        if a != b
    }
    (folder / "arama.py").write_text(
        f"METIN = {texts!r}\n\n\ndef parcalar():\n    return METIN\n\n\ndef ara(soru, limit):\n"
        "    kelimeler = set(soru.lower().replace('?', '').split())\n"
        "    puan = {k: len(kelimeler & set(m.split())) for k, m in METIN.items()}\n"
        "    return sorted((k for k in puan if puan[k] > 1), key=lambda k: -puan[k])[:limit]\n",
        encoding="utf-8",
    )
    rows = [f"{text} nerede?,{i}" for i, text in list(texts.items())[:26]]
    (folder / "sorular.csv").write_text("soru,dogru\n" + "\n".join(rows), encoding="utf-8")
    assert main(["inspect", str(tmp_path)]) == 0
    found = json.loads((folder / "rapor.json").read_text(encoding="utf-8"))
    split = [b for b in found if b["duzeltme"] == ["bitisik_ayirma"]]
    assert [b["bozulma"] for b in split] == [["bosluk_eksik"]]
    assert split[0]["duzeltme_yazimi_onariyor"]
    assert "**bitisik_ayirma:**" in (folder / "rapor.md").read_text(encoding="utf-8")
