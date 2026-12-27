import importlib.util
import json
import random
from pathlib import Path

import pytest

from rag_dedektifi.local import copy_example
from rag_dedektifi.variations import COMPONENTS

SCRIPT = Path(__file__).parents[1] / "betikler" / "yeni_sinav.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("yeni_sinav", SCRIPT)
exam = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(exam)


def finding(name, verdict="DOĞRULANDI", fix=None, works=None):
    fixes = [fix] if fix else []
    return {"bozulma": [name], "duzeltme": fixes, "karar": verdict, "duzeltme_ise_yariyor": works}


@pytest.fixture
def folder(tmp_path):
    """Uydurma projeler: `ascii` bildiriliyor, `kucuk_harf` için rapor DOĞRULANMADI diyor."""

    def write(loss, projects=8, reported=lambda n: True, net=0.2):
        for n in range(projects):
            losses = dict.fromkeys(COMPONENTS, 0.05) | {"ascii": loss(n), "kucuk_harf": 0.5}
            nets = {name: {"yazim_duzeltme": net} for name in COMPONENTS}
            test = {"soru": 30, "bulunan": 25, "kayip": losses, "net": nets}
            rows = [finding("kucuk_harf", "DOĞRULANMADI")]
            if reported(n):
                rows += [finding("ascii"), finding("ascii", fix="yazim_duzeltme", works=True)]
            for job, content in [("test", test), *((seed, rows) for seed in exam.SEEDLER)]:
                name = "test.json" if job == "test" else "rapor.json"
                path = tmp_path / f"aday{n}-{job}" / name
                path.parent.mkdir()
                path.write_text(json.dumps(content), encoding="utf-8")
        return tmp_path

    return write


def test_split_is_repeatable_and_hides_the_held_out_questions(tmp_path):
    splits = []
    for name in ("bir", "iki"):
        copy_example(tmp_path / name)
        exam.ayir(tmp_path / name)
        read = lambda path: path.read_text("utf-8").splitlines()[1:]  # noqa: E731
        tool = read(tmp_path / name / "dedektif" / "sorular.csv")
        splits.append((tool, read(tmp_path / name / exam.TEST)))
    assert splits[0] == splits[1]
    assert (len(splits[0][0]), len(splits[0][1])) == (18, 9)
    assert not set(splits[0][0]) & set(splits[0][1])
    with pytest.raises(SystemExit, match="zaten ayrılmış"):
        exam.ayir(tmp_path / "bir")


def test_real_weaknesses_pass_both_measures(folder, capsys):
    exam.karar(folder(lambda n: 0.4 + n / 100), 8)
    out = capsys.readouterr().out
    assert out.count("KARAR: yeni projelerde de geçerli") == 2
    assert "p = 0.0078" in out
    assert "DOĞRULANDI: 8 / 8" in out and "SINIRDA: 0 / 0" in out


def test_unconfirmed_findings_count_as_not_reported(folder):
    tests, reports = exam.oku(folder(lambda n: 0.4, projects=1))
    # 0,4 - (0,5 + 9 x 0,05) / 10: rapor "DOĞRULANMADI" dediği için kucuk_harf öteki tarafta.
    assert exam.acik_farki(tests["aday0"], reports["aday0"][611]) == pytest.approx(0.305)


def test_noise_does_not_pass_and_fixes_are_not_judged(folder, capsys):
    exam.karar(folder(lambda n: 0.0 if n % 2 else 0.2), 8)
    out = capsys.readouterr().out
    assert "KARAR: kanıtlanmadı" in out
    assert "KARAR: sınanmadı" in out
    assert "geçerli" not in out


def test_too_few_reporting_projects_cannot_pass(folder, capsys):
    exam.karar(folder(lambda n: 0.9, reported=lambda n: n < 5), 8)
    out = capsys.readouterr().out
    assert "5 / 8 projede bildirildi" in out
    assert "KARAR: kanıtlanmadı" in out


def test_no_decision_while_a_measurement_is_missing(folder):
    path = folder(lambda n: 0.4)
    (path / "aday3-613" / "rapor.json").unlink()
    with pytest.raises(SystemExit, match="aday3"):
        exam.karar(path, 8)


def test_false_alarm_rate_is_low_when_findings_are_random():
    """Araç rastgele açık bildirseydi: sınavı geçme oranı sınırın altında kalmalı."""
    rng, passed = random.Random(0), 0
    for _ in range(400):
        differences = []
        for _ in range(8):
            losses = {name: rng.random() * 0.4 for name in COMPONENTS}
            named = [finding(name) for name in rng.sample(list(COMPONENTS), 3)]
            differences.append(exam.acik_farki({"kayip": losses}, named))
        average = sum(differences) / 8
        p = exam.signed_rank_p([round(d, 6) for d in differences])
        passed += p < exam.SINIR and average > 0
    assert passed / 400 < 0.05
