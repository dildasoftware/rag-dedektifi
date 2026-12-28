import importlib.util
import json
import sys
from pathlib import Path

import pytest

from rag_dedektifi.cli import main
from rag_dedektifi.variations import COMPONENTS

FOLDER = Path(__file__).parents[1] / "betikler"
if not FOLDER.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)


@pytest.fixture
def exam(monkeypatch):
    monkeypatch.syspath_prepend(str(FOLDER))
    spec = importlib.util.spec_from_file_location("u", FOLDER / "ucuncu_sinav.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    for name in ("tahmin_sinavi", "yeni_sinav"):
        sys.modules.pop(name, None)


def projects(count, informed=True):
    """Her projenin kaybı farklı; bilgili araç onu birebir ölçer."""
    truth = {i: {"ascii": (i * 7 % count) / count} for i in range(count)}
    tool = truth if informed else {i: truth[(i + 1) % count] for i in range(count)}
    return tool, truth, dict.fromkeys(range(count), "kelime")


def test_rival_uses_other_projects_of_the_same_kind(exam):
    losses = {i: {"ascii": i / 10} for i in range(6)} | {9: {"ascii": 0.9}}
    kinds = dict.fromkeys(range(6), "kelime") | {9: "modelli"}
    assert exam.rakip(0, losses, kinds) == {"ascii": pytest.approx(0.3)}
    # Aynı türden dört başka proje yoksa bütün ötekiler kullanılır.
    assert exam.rakip(9, losses, kinds) == {"ascii": pytest.approx(0.25)}


def test_early_look_full_look_and_too_few_projects(exam):
    assert exam.sinav(*projects(15)) == (8, True)
    assert exam.sinav(*projects(7)) == (7, None)
    assert exam.sinav(*projects(10, informed=False)) == (8, False)
    assert exam.sinav(*projects(13, informed=False)) == (13, False)


def test_untried_corruption_gives_no_credit(exam):
    tool, truth, kinds = projects(8)
    assert set(exam.puanlar(tool, truth, kinds).values()) != {0}
    assert exam.puanlar(tool | {0: {}}, truth, kinds)[0] == 0


def test_blind_tool_rarely_passes_and_informed_tool_usually_does(exam):
    assert exam.benzetim(67, 33, 1.5, bilgisiz=True, tekrar=200)[0] < 0.05
    assert exam.benzetim(67, 33, 1.5, tekrar=200)[0] > 0.8


def test_report_lists_every_tried_corruption(exam, tmp_path):
    assert main(["demo", str(tmp_path / "p")]) == 0
    rows = json.loads((tmp_path / "p/dedektif/rapor.json").read_text(encoding="utf-8"))
    losses = exam.rapordan(rows)
    report = (tmp_path / "p/dedektif/rapor.md").read_text(encoding="utf-8")
    assert "Bütçe yetmediği için denenmedi" in report or losses.keys() >= COMPONENTS.keys()
    assert {r["karar"] for r in rows} >= {"DOĞRULANDI", "BELİRGİN AÇIK YOK"}
    assert all(0 <= loss <= 1 for loss in losses.values())


def row(name, loss, fix=None, repairs=None):
    return {
        "bozulma": [name],
        "duzeltme": [fix] if fix else [],
        "karar": "DOĞRULANDI",
        "kayip": loss,
        "duzeltme_ise_yariyor": True if fix else None,
        "duzeltme_yazimi_onariyor": repairs,
    }


@pytest.fixture
def folder(exam, monkeypatch, tmp_path):
    """Uydurma ölçümler: araç kaybı tam biliyor; üç düzeltmeden ikisi onarıyor."""
    monkeypatch.setattr(exam, "arama_turu", lambda name: "modelli")

    def write(count, repairs=True):
        for n in range(count):
            loss = (n * 7 % count) / count
            nets = {"yazim_duzeltme": 0.1 + n / 100, "bitisik_ayirma": 0.2, "kucuk_harfe_cevir": -9}
            test = {"soru": 40, "bulunan": 30, "kayip": {"ascii": loss}, "net": {"ascii": nets}}
            rows = [row("ascii", loss), row("ascii", loss, "kucuk_harfe_cevir", False)]
            rows += [row("ascii", loss, fix, repairs) for fix in list(nets)[:2]]
            for job, name, content in (
                ("test", "test.json", test),
                ("621", "rapor.json", rows),
            ):
                path = tmp_path / f"s3-{n + 1}-{job}" / name
                path.parent.mkdir()
                path.write_text(json.dumps(content), encoding="utf-8")
        return tmp_path

    return write


def test_decision_reads_projects_in_draw_order(exam, folder):
    tests, _ = exam.oku(folder(11), 11)
    assert list(tests)[:3] == ["s3-1", "s3-2", "s3-3"] and list(tests)[-1] == "s3-11"


def test_informed_tool_passes_both_measures(exam, folder, capsys):
    exam.karar(folder(8), 8)
    out = capsys.readouterr().out
    assert "KARAR: görülmemiş projelerde de geçerli" in out
    # Yazımı onarmayan düzeltme (-9) ortalamaya girmiyor.
    assert "s3-1       +15.0 puan" in out
    assert "KARAR: geçerli" in out
    assert "DOĞRULANDI: 7 / 8" in out


def test_too_few_repairs_are_not_judged(exam, folder, capsys):
    exam.karar(folder(8, repairs=False), 8)
    assert "0 projede öneri var, 6 gerekiyor" in capsys.readouterr().out


def test_no_decision_while_a_measurement_is_missing(exam, folder):
    path = folder(8)
    (path / "s3-3-621" / "rapor.json").unlink()
    with pytest.raises(SystemExit, match="s3-3"):
        exam.karar(path, 8)
    with pytest.raises(SystemExit, match="eksik"):
        exam.oku(path, 7)


def test_real_measurement_covers_every_fix_the_report_can_suggest(exam, tmp_path, capsys):
    """Kurgusal projeyle baştan sona: böl, aracı çalıştır, saklananları ölç, kararı yaz."""
    project = tmp_path / "p"
    assert main(["demo", str(project)]) == 0
    source = sys.modules["yeni_sinav"]
    source.ayir(project)
    assert main(["inspect", str(project), "--seed", "621"]) == 0
    for job in ("test", "621"):
        (tmp_path / "o" / f"ornek-{job}").mkdir(parents=True)
    (project / "dedektif/rapor.json").rename(tmp_path / "o/ornek-621/rapor.json")
    fixes = exam.QUERY_FIXES | exam.TARGETED_FIXES
    exam.olc(project, tmp_path / "o/ornek-test/test.json", fixes)
    test = json.loads((tmp_path / "o/ornek-test/test.json").read_text(encoding="utf-8"))
    assert all(set(nets) == set(fixes) for nets in test["net"].values())
    exam.karar(tmp_path / "o", 1)
    assert "proje sayısı yetersiz" in capsys.readouterr().out
