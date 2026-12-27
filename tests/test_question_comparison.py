import importlib.util
import sys
from pathlib import Path

import pytest

from rag_dedektifi.lab import Finding

FOLDER = Path(__file__).parents[1] / "betikler"
if not FOLDER.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
SAMPLE = FOLDER.parent / "src" / "rag_dedektifi" / "ornek"


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(FOLDER))
    spec = importlib.util.spec_from_file_location("k", FOLDER / "soru_karsilastir.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    for name in ("soru_olc", "soru_denetle"):
        sys.modules.pop(name, None)


def table(script, count, **losses):
    """`losses`: bozulma başına kaybolan ilk soru sayısı."""
    return [
        {name: float(i < losses.get(name, 0)) for name in script.COMPONENTS} for i in range(count)
    ]


def review(bad=0):
    return [{"soru": f"s{i}?", "karar": "olmaz" if i < bad else "olur"} for i in range(10)]


def test_review_gate(script):
    questions = [{"soru": f"s{i}?"} for i in range(20)]
    assert script.denetim_sorunu(questions, review()) is None
    assert "yeniden yazılmalı" in script.denetim_sorunu(questions, review(bad=2))
    assert "10 soru" in script.denetim_sorunu(questions, review()[:9])
    assert "10 soru" in script.denetim_sorunu(
        questions, [*review()[:9], {"soru": "x", "karar": ""}]
    )
    # Tek hatalı soru düzeltilmeden deneme başlamaz.
    assert "uygulanmamış" in script.denetim_sorunu(questions, review(bad=1))
    assert script.denetim_sorunu(questions[1:], review(bad=1)) is None


def test_hidden_weakness_fails_and_visible_weakness_passes(script):
    own = table(script, 40, buyuk_harf=15, harf_eksik=4)
    weak = script.net_aciklar(own)
    assert weak == ["buyuk_harf"]  # 4 / 40 yalnızca SINIRDA
    assert script.gizlenen(weak, table(script, 35)) == ["buyuk_harf"]
    assert script.gizlenen(weak, table(script, 35, buyuk_harf=4)) == []
    assert script.karar(weak, weak, 35).startswith("GEÇMEDİ")
    assert script.karar(weak, [], 35).startswith("GEÇTİ")
    assert script.karar([], [], 35).startswith("SINANAMADI")
    # 34 soruda kural hiçbir açığı yakalayamaz; boş yere "geçti" denmez.
    assert script.karar(weak, [], 34).startswith("SINANAMADI")


def test_permutation_separates_same_and_different_sources(script):
    same = table(script, 40, buyuk_harf=10)
    assert script.karistirma_p(same, same, tekrar=200) == 1.0
    assert script.karistirma_p(same, table(script, 40, buyuk_harf=35), tekrar=200) < 0.05


def test_losses_match_the_lab(script):
    with script.open_local(SAMPLE) as search:
        rows = script.kayiplar(search, SAMPLE / "dedektif" / "sorular.csv")
        data = script.build_dataset(search.passages(), SAMPLE / "dedektif" / "sorular.csv")
        lab = script.Lab(data, lambda fixes: search, "kesif", seed=0, fixes=script.QUERY_FIXES)
        for name, rate in script.oranlar(rows).items():
            expected = lab.verify(Finding((name,)))
            assert rate * len(rows) == pytest.approx(expected.loss)


def test_nothing_is_searched_without_committed_review(script, tmp_path, monkeypatch):
    monkeypatch.setattr(script, "open_local", lambda _: pytest.fail("arama yapıldı"))
    questions, reviewed = tmp_path / "sorular.csv", tmp_path / "denetim.csv"
    questions.write_text("soru,dogru\ns0?,a\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="kaydedilmemiş"):
        script.main(SAMPLE, questions, reviewed)
    monkeypatch.setattr(script, "kayitli", lambda _: True)
    reviewed.write_text("soru,karar\ns0?,olmaz\ns1?,olmaz\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="denetimi geçmedi"):
        script.main(SAMPLE, questions, reviewed)
