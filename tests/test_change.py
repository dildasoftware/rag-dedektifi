import json

import pytest

from rag_dedektifi.change import chance, change_report, compare, verdict
from rag_dedektifi.cli import main
from rag_dedektifi.local import LocalError


@pytest.fixture
def demo(tmp_path, capsys):
    folder = tmp_path / "p"
    assert main(["demo", str(folder)]) == 0
    assert main(["diff", str(folder)]) == 0
    assert "saklandı" in capsys.readouterr().out
    return folder


def edit(folder, name, old, new):
    path = folder / "dedektif" / name
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_nothing_changed(demo, capsys):
    before = (demo / "dedektif/onceki.json").read_bytes()
    assert main(["diff", str(demo)]) == 0
    out = capsys.readouterr().out
    assert out.count("hiçbir soru değişmedi") == 2 and "DİKKAT" not in out
    assert (demo / "dedektif/onceki.json").read_bytes() == before  # kendiliğinden ezilmez


def test_ready_code_shows_up_as_an_improvement(demo, capsys):
    bridge = demo / "dedektif/arama.py"
    original = bridge.read_text(encoding="utf-8")
    bridge.write_text(
        "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).parent))\n"
        + original.replace("def ara(", "def _asil(")
        + "\n\nfrom duzeltme import Duzeltici\n_duzelt = Duzeltici(dict(parcalar()).values())\n\n\n"
        "def ara(soru, limit):\n    return _asil(_duzelt(soru), limit)\n",
        encoding="utf-8",
    )
    assert main(["diff", str(demo)]) == 0
    out = capsys.readouterr().out
    assert "Düzgün yazım: hiçbir soru değişmedi" in out
    better = int(out.split("Bozuk yazımlar: ")[1].split(". ")[1].split(" soru")[0])
    assert better >= 3
    assert "| Türkçe" not in out  # tablo dosyada
    assert (demo / "dedektif/karsilastirma.md").exists()


def test_changed_questions_are_left_out_and_reported(demo, capsys):
    path = demo / "dedektif/sorular.csv"
    lines = path.read_text(encoding="utf-8").strip().split("\n")
    new = "Yepyeni bir soru mu?," + lines[-1].split(",")[-1]
    path.write_text("\n".join([*lines[:-2], new]), encoding="utf-8")
    assert main(["diff", str(demo)]) == 0
    out = capsys.readouterr().out
    assert "1 yeni, 2 silinmiş" in out and "ortak 25 soru" in out


def test_limit_is_checked_before_any_measurement(demo, capsys):
    assert main(["diff", str(demo), "--max-searches", "10"]) == 1
    assert "buna yetmiyor" in capsys.readouterr().err


def test_unreadable_baseline_is_not_overwritten(demo, capsys):
    path = demo / "dedektif/onceki.json"
    path.write_text("{bozuk", encoding="utf-8")
    assert main(["diff", str(demo)]) == 1
    assert "okunamadı" in capsys.readouterr().err and path.read_text(encoding="utf-8") == "{bozuk"


def shot(found, correct="p1", digest="a", kinds=()):
    return {
        "bicim": 1,
        "parcalar": {"sayi": 10, "kelime": 50, "ozet": digest},
        "sorular": {
            q: {"dogru": [correct], "metin": {}, "bulundu": {"duzgun": f, **dict(kinds)}}
            for q, f in found.items()
        },
    }


def test_gains_losses_and_warnings():
    change = compare(
        shot({"a": True, "b": False, "c": True}),
        shot({"a": False, "b": True, "c": True}, "p2", "b"),
    )
    assert (change.gained, change.lost) == (["b"], ["a"])
    assert change.rows["duzgun"] == (3, 2, 2, 1, 1)
    assert "3 sorunun doğru parçası" in change.warnings[0] and "parça" in change.warnings[1]
    assert "- b" in change_report("x", change)
    with pytest.raises(LocalError):
        compare(shot({"a": True}), shot({"z": True}))


def test_small_differences_are_not_called_an_improvement():
    assert chance(5, 5) == 1.0 and chance(6, 0) == pytest.approx(2 / 64)
    assert "şans olabilir" in verdict("x", 6, 0)
    assert "İYİLEŞTİ" in verdict("x", 7, 0) and "KÖTÜLEŞTİ" in verdict("x", 1, 10)


def test_saved_file_is_plain_json(demo):
    saved = json.loads((demo / "dedektif/onceki.json").read_text(encoding="utf-8"))
    assert len(saved["sorular"]) == 27
