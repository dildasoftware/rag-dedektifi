"""Ajanın karşılaştırılacağı basit yöntemler. Dil modeli kullanmazlar.

Aynı deney ortamını, bütçeyi ve doğrulamayı kullanırlar. Bulguyu da sabit bir kuralla yazarlar:
yeterince büyük kayıplar ve net etkisi yeterli düzeltmeler, etkisi büyükten küçüğe.
"""

import random
from collections.abc import Callable

from rag_dedektifi.experience import Memory
from rag_dedektifi.lab import Experiment, Finding, Lab, LabError
from rag_dedektifi.planner import Planner, worst_without
from rag_dedektifi.variations import COMPONENTS

MAX_FINDINGS = 6  # ajanın sonuç aşamasındaki tur sınırıyla aynı
_MAX_TRIES = 300


def random_policy(lab: Lab, rng: random.Random) -> None:
    """Her seferinde rastgele bir bozulma birleşimi ya da rastgele bir düzeltme dener."""
    for _ in range(_MAX_TRIES):
        try:
            if lab.experiments and rng.random() < 0.5:
                target = rng.choice(lab.experiments)
                lab.run(target.components, [rng.choice(lab.allowed_fixes)])
            else:
                lab.run(rng.sample(list(COMPONENTS), rng.randint(1, 3)))
        except LabError:
            continue


def fixed_policy(lab: Lab, rng: random.Random) -> None:
    """Bütün bozulmaları tek tek dener, sonra en kayıplı olana düzeltmeleri sırayla uygular."""
    try:
        for name in COMPONENTS:
            lab.run([name])
        for fix in lab.allowed_fixes:
            if target := worst_without(lab, fix):
                lab.run(target.components, [fix])
    except LabError:
        return


def ucb_policy(lab: Lab, rng: random.Random, memory: Memory | None = None) -> None:
    """Planlayıcının hep ilk önerisini uygular (UCB1)."""
    planner = Planner(lab, rng, memory)
    while candidate := planner.best():
        planner.run(candidate)


def shortlist_policy(lab: Lab, rng: random.Random, memory: Memory | None = None) -> None:
    """Listeli ajanın kontrolü: aynı kısa listeden rastgele seçer.

    Ajan bunu geçemezse, dil modelinin seçimi listenin kendisine bir şey katmıyor demektir.
    """
    planner = Planner(lab, rng, memory)
    while options := planner.shortlist():
        planner.run(rng.choice(options))


def stepwise_policy(lab: Lab, rng: random.Random, memory: Memory | None = None) -> None:
    """Bozulmaları sırayla dener; kayıp görünce, işe yarayan düzeltmeyi bulana dek düzeltme arar.

    Sıra rastgeledir. Hafıza verilirse tek fark, sıranın önceki deneyime göre dizilmesidir.
    """
    components = rng.sample(list(COMPONENTS), len(COMPONENTS))
    for name in memory.order_components(components) if memory else components:
        fixes = rng.sample(lab.allowed_fixes, len(lab.allowed_fixes))
        try:
            experiment = lab.run([name])
            if not experiment.is_notable:
                continue
            for fix in memory.order_fixes(name, fixes) if memory else fixes:
                if lab.run([name], [fix]).is_notable:
                    break
        except LabError:  # bütçe bu deneye yetmiyor; daha ucuz bir deney hâlâ sığabilir
            continue


POLICIES: dict[str, Callable[[Lab, random.Random], None]] = {
    "rastgele": random_policy,
    "sabit": fixed_policy,
    "ucb": ucb_policy,
    "adimli": stepwise_policy,
}


def rule_findings(lab: Lab) -> list[Finding]:
    def effect(experiment: Experiment) -> float:
        return experiment.net if experiment.fixes else len(experiment.lost)

    chosen = [e for e in lab.measured if e.is_notable]
    chosen.sort(key=lambda e: (-effect(e), len(e.components), e.number))
    return [Finding(e.components, e.fixes, "") for e in chosen[:MAX_FINDINGS]]
