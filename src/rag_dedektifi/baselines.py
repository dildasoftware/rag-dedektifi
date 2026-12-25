"""Ajanın karşılaştırılacağı basit yöntemler. Dil modeli kullanmazlar.

Aynı deney ortamını, bütçeyi ve doğrulamayı kullanırlar. Bulguyu da sabit bir kuralla yazarlar:
yeterince büyük kayıplar ve net etkisi yeterli düzeltmeler, etkisi büyükten küçüğe.
"""

import math
import random
from collections.abc import Callable

from rag_dedektifi.experience import Memory
from rag_dedektifi.lab import Experiment, Finding, Lab, LabError
from rag_dedektifi.variations import COMPONENTS

MAX_FINDINGS = 6  # ajanın sonuç aşamasındaki tur sınırıyla aynı
_MAX_TRIES = 300


def _worst_without(lab: Lab, fix: str) -> Experiment | None:
    """`fix` henüz denenmemiş olan en kayıplı deney."""
    plain = [e for e in lab.experiments if not e.fixes and lab.find(e.components, [fix]) is None]
    return max(plain, key=lambda e: len(e.lost), default=None)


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
            if target := _worst_without(lab, fix):
                lab.run(target.components, [fix])
    except LabError:
        return


def ucb_policy(lab: Lab, rng: random.Random, memory: Memory | None = None) -> None:
    """Üst güven sınırı (UCB1): iyi sonuç verene ağırlık verir, az denenene de şans tanır.

    Kollar bozulmalar ve düzeltmelerdir. Bir bozulma, o ana dek en çok kayıp veren uyumlu
    bozulmayla birlikte; bir düzeltme, denenmediği en kayıplı deneyde sınanır.

    Hafıza yalnızca ilk turun sırasını belirler; sonrasında kararı bu sistemin sonuçları verir.
    """
    arms = list(COMPONENTS) + list(lab.allowed_fixes)
    rng.shuffle(arms)
    if memory:
        fixes = [arm for arm in arms if arm not in COMPONENTS]
        arms = memory.order_components([arm for arm in arms if arm in COMPONENTS]) + fixes
    rewards: dict[str, list[float]] = {arm: [] for arm in arms}
    closed: set[str] = set()
    while open_arms := [arm for arm in arms if arm not in closed]:
        pulls = sum(len(values) for values in rewards.values())

        def score(arm: str, pulls: int = pulls) -> float:
            values = rewards[arm]
            if not values:
                # Düzeltme ancak ortada bir kayıp varsa denenebilir.
                return math.inf if arm in COMPONENTS else 1e6
            return sum(values) / len(values) + math.sqrt(2 * math.log(pulls) / len(values)) / 4

        arm = max(open_arms, key=score)
        experiment = _pull(lab, arm, rewards)
        if experiment is None:
            closed.add(arm)
        elif arm in COMPONENTS:
            rewards[arm].append(len(experiment.lost) / experiment.total)
        else:
            rewards[arm].append(max(0.0, experiment.net / experiment.total))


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


def _pull(lab: Lab, arm: str, rewards: dict[str, list[float]]) -> Experiment | None:
    if arm not in COMPONENTS:
        target = _worst_without(lab, arm)
        options = [(target.components, [arm])] if target else []
    elif not rewards[arm]:
        options = [([arm], [])]
    else:
        partners = sorted(
            (name for name in COMPONENTS if name != arm and rewards[name]),
            key=lambda name: -max(rewards[name]),
        )
        options = [([arm, name], []) for name in partners]
    for components, fixes in options:
        try:
            if lab.find(components, fixes) is None:
                return lab.run(components, fixes)
        except LabError:
            continue
    return None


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
    return [Finding(e.components, e.fixes, "kuralla yazıldı") for e in chosen[:MAX_FINDINGS]]
