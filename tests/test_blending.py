import importlib.util
import random
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "betikler" / "birlestirme.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("birlestirme", SCRIPT)
blend = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(blend)


def test_expected_error_formula_matches_simulation():
    rng, real, prior, n, m = random.Random(0), 0.15, 0.05, 20, 10
    errors = []
    for _ in range(40000):
        lost = sum(rng.random() < real for _ in range(n))
        errors.append(((lost + m * prior) / (n + m) - real) ** 2)
    formula = blend.beklenen_hata({"ascii": real}, {"ascii": prior}, n, m)
    assert sum(errors) / len(errors) == pytest.approx(formula, rel=0.03)


def test_raw_and_prior_are_the_two_ends():
    real, prior = {"ascii": 0.2}, {"ascii": 0.1}
    assert blend.beklenen_hata(real, prior, 20, 0) == pytest.approx(0.2 * 0.8 / 20)
    assert blend.beklenen_hata(real, prior, 20, None) == pytest.approx(0.01)
    assert blend.beklenen_hata(real, prior, 20, 10**9) == pytest.approx(0.01)


def test_weight_is_chosen_without_seeing_the_left_out_system():
    pool = {"kelime": [{"ascii": loss} for loss in (0.05, 0.1, 0.15, 0.2, 0.1)]}
    before = blend.m_sec(pool, ("kelime", 4), 35)
    pool["kelime"][4] = {"ascii": 0.95}
    assert blend.m_sec(pool, ("kelime", 4), 35) == before


def test_hiding_probability():
    assert blend.gizleme_olasiligi(0.3, 0.0, 20, 0) == 0  # ham ölçüm kendini gizlemez
    # m = 20 ve önceki tahmin 0: 20 soruda 2 ya da 3 kayıp eşiğin altına iner.
    expected = sum(blend.comb(20, k) * 0.3**k * 0.7 ** (20 - k) for k in (2, 3))
    assert blend.gizleme_olasiligi(0.3, 0.0, 20, 20) == pytest.approx(expected)
