import importlib.util
import json
import sys
from pathlib import Path

import pytest

from rag_dedektifi.cli import main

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
    sys.modules.pop("tahmin_sinavi", None)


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
    assert "Bütçe yetmediği için denenmedi" in report or len(losses) == 11
    assert {r["karar"] for r in rows} >= {"DOĞRULANDI", "BELİRGİN AÇIK YOK"}
    assert all(0 <= loss <= 1 for loss in losses.values())
