import importlib.util
from itertools import product
from pathlib import Path

import pytest

from rag_dedektifi.compare import signed_rank_p

SCRIPT = Path(__file__).parents[1] / "betikler" / "tahmin_sinavi.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("tahmin_sinavi", SCRIPT)
exam = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(exam)


def test_correct_silence_counts_as_information():
    """Tipik proje %20 kaybediyor, bu proje hiç: araç "kayıp yok" dediği için puan alır."""
    assert exam.tahmin_farki({"ascii": 0.2}, {"ascii": 0.0}, {"ascii": 0.0}) == pytest.approx(0.04)
    assert exam.tahmin_farki({"ascii": 0.0}, {"ascii": 0.2}, {"ascii": 0.0}) < 0


def test_unmeasured_corruption_gives_no_credit():
    assert exam.tahmin_farki({"ascii": 0.2}, {}, {"ascii": 0.0}) == 0


def test_rival_is_not_inflated_by_one_fragile_project():
    projects = [{"ascii": 0.0}, {"ascii": 0.1}, {"ascii": 0.9}]
    assert exam.genel_tahmin(projects) == {"ascii": 0.1}


def test_a_tool_that_does_not_measure_the_project_fails():
    assert exam.gecme_orani(12, bilgisiz=True, tekrar=300) < 0.05
    assert exam.gecme_orani(24, tekrar=300) > 0.7


@pytest.mark.parametrize("values", [[1, 2, 3, -4], [1, 1, -1, 2, 0], [0.5, -0.5, 3, 3, 3, -2, 7]])
def test_fast_p_value_equals_full_enumeration(values):
    nonzero = sorted((v for v in values if v), key=abs)
    sizes = [abs(v) for v in nonzero]
    ranks = [sum(s < size for s in sizes) + (sizes.count(size) + 1) / 2 for size in sizes]
    positive = sum(r for r, v in zip(ranks, nonzero, strict=True) if v > 0)
    extreme = min(positive, sum(ranks) - positive)
    signs = list(product((0, 1), repeat=len(ranks)))
    tail = sum(sum(r for r, s in zip(ranks, row, strict=True) if s) <= extreme for row in signs)
    assert signed_rank_p(values) == pytest.approx(min(1, 2 * tail / len(signs)))
