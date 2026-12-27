import importlib.util
import subprocess
import sys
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
        ("Ödünç alınan kitaplar kaç günde iade edilir?", "on beş gün", "fazla kolay"),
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


def test_each_style_has_its_own_difficulty_band():
    formal = "Alınan kitap hangi sürede teslim edilir?"  # 2 / 5 ortak
    casual = "Aldığım romanı en geç ne zaman geri getireyim, gün sınırı var mı?"
    foreign = "Romanı ne zaman getireyim?"
    assert check.sorunlar(formal, "on beş gün", PASSAGE, "terim") == []
    assert check.sorunlar(casual, "on beş gün", PASSAGE, "gunluk") == []
    assert "fazla kolay" in check.sorunlar(formal, "on beş gün", PASSAGE, "gunluk")[0]
    assert "fazla zor" in check.sorunlar(casual, "on beş gün", PASSAGE, "terim")[0]
    assert "fazla zor" in check.sorunlar(foreign, "on beş gün", PASSAGE, "gunluk")[0]


def test_style_depends_only_on_the_passage_and_both_styles_occur():
    styles = [check.uslup(f"parca_{i}") for i in range(200)]
    assert styles == [check.uslup(f"parca_{i}") for i in range(200)]
    assert 70 < styles.count("terim") < 130


def test_questions_are_searched_only_after_they_are_committed(tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    monkeypatch.setitem(sys.modules, "soru_denetle", check)
    spec = importlib.util.spec_from_file_location("soru_olc", SCRIPT.with_name("soru_olc.py"))
    measure = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(measure)

    def git(*command):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", *identity, *command], cwd=tmp_path, check=True, capture_output=True)

    questions = tmp_path / "sorular.csv"
    questions.write_text("soru,dogru\n", encoding="utf-8")
    git("init")
    assert not measure.kayitli(questions)
    git("add", ".")
    assert not measure.kayitli(questions)
    git("commit", "-m", "sorular")
    assert measure.kayitli(questions)
    questions.write_text("soru,dogru\nyeni?,1\n", encoding="utf-8")
    assert not measure.kayitli(questions)
    with pytest.raises(SystemExit, match="kaydedilmemiş"):
        measure.main(tmp_path, questions)

    sample = SCRIPT.parents[1] / "src" / "rag_dedektifi" / "ornek"
    rows = (sample / "dedektif" / "sorular.csv").read_text(encoding="utf-8-sig").splitlines()
    questions.write_text("\n".join(rows[:4]) + "\n", encoding="utf-8")
    git("commit", "-am", "örnek sorular")
    measure.main(sample, questions)
    assert "/ 3" in capsys.readouterr().out
