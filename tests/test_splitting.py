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
