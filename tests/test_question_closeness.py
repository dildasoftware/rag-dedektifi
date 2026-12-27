import importlib.util
import sys
from pathlib import Path

import pytest

FOLDER = Path(__file__).parents[1] / "betikler"
if not FOLDER.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(FOLDER))
    spec = importlib.util.spec_from_file_location("y", FOLDER / "soru_yakinligi.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("soru_denetle", None)


def test_rank_correlation(script):
    assert script.sira_korelasyonu([1, 2, 3], [9, 5, 1]) == pytest.approx(-1)
    assert script.sira_korelasyonu([1, 1, 2, 3], [1, 1, 2, 3]) == pytest.approx(1)
    assert script.sira_korelasyonu([1, 1, 1], [1, 2, 3]) is None


def test_decision(script):
    assert script.karar([-0.3] * 5).startswith("SINANAMADI")
    assert script.karar([-0.1, -0.2, -0.3, -0.4, -0.5, -0.6, -0.7]).startswith("GEÇTİ")
    assert script.karar([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]).startswith("KANITLANMADI")
    assert script.karar([-0.1, 0.2, -0.3, 0.4, -0.5, 0.6, -0.7]).startswith("KANITLANMADI")
