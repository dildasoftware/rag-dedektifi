import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "betikler" / "soru_denetle.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("soru_denetle", SCRIPT)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

PASSAGE = (
    "Ödünç alınan kitaplar on beş gün içinde iade edilmelidir. Geciken her gün 2 TL ücret alınır."
)


def test_natural_question_passes():
    question = "Aldığım kitabı ne zamana kadar geri getirmem lazım?"
    assert check.sorunlar(question, "on beş gün içinde", PASSAGE) == []


@pytest.mark.parametrize(
    ("question", "evidence", "problem"),
    [
        ("Ödünç alınan kitaplar kaç günde iade edilir?", "on beş gün", "içerik kelimelerinin"),
        ("Geciken her gün 2 TL mi?", "2 TL", "art arda 5 ortak"),
        ("Kitabı ne zaman getireyim?", "on altı gün", "kanıt parçada yok"),
        ("Bu metne göre ne zaman getireyim?", "on beş gün", "gönderme"),
        ("Kitabı ne zaman getireyim", "on beş gün", "soru işareti"),
    ],
)
def test_rule_breaking_questions_are_caught(question, evidence, problem):
    assert any(problem in p for p in check.sorunlar(question, evidence, PASSAGE))


def test_suffixes_and_turkish_capitals_do_not_hide_copying():
    assert check.ortak_oran("KİTAPLARIN iadesi?", PASSAGE) == 1.0
