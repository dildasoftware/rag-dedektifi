import random

import pytest

from rag_dedektifi.baselines import MAX_FINDINGS, POLICIES, rule_findings
from rag_dedektifi.lab import FixEffect, Verdict
from rag_dedektifi.report import score
from rag_dedektifi.variations import COMPONENTS


@pytest.mark.parametrize("name", POLICIES)
def test_policies_respect_the_budget_and_are_repeatable(make_lab, name):
    labs = [make_lab(budget=70) for _ in range(2)]
    for lab in labs:
        POLICIES[name](lab, random.Random(3))
        assert 0 < lab.spent <= 70
        assert len(rule_findings(lab)) <= MAX_FINDINGS
    assert labs[0].experiments == labs[1].experiments


@pytest.mark.parametrize("name", ["sabit", "ucb"])
def test_systematic_policies_try_every_corruption_first(make_lab, name):
    lab = make_lab(budget=1000)
    POLICIES[name](lab, random.Random(1))
    first = [e.components for e in lab.experiments[: len(COMPONENTS)]]
    assert {c for components in first for c in components} == set(COMPONENTS)
    assert any(e.fixes for e in lab.experiments)


def test_score_counts_only_confirmed_findings():
    real = Verdict(40, 10, {"ascii": 10}, FixEffect(8, 1, 0, 1))
    padded = Verdict(40, 12, {"ascii": 10, "gundelik": 0})
    harmful = Verdict(40, 14, {"ascii": 14}, FixEffect(3, 5, 0, 5))
    small = Verdict(40, 1, {"ascii": 1})
    assert score([real, padded, harmful, small]) == {
        "bulgu": 4,
        "dogrulanan": 1,
        "en_buyuk_kayip": 10,
        "en_iyi_duzeltme_net": 6,
    }
    assert score([])["dogrulanan"] == 0
