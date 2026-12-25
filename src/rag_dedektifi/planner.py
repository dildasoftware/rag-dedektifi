"""Deney planlayıcı: sıradaki deneyi UCB1 (üst güven sınırı) kuralıyla önerir.

İyi sonuç verene ağırlık verir, az denenene de şans tanır. Dil modeli kullanmaz. `ucb` yöntemi hep
ilk öneriyi uygular; listeli ajan kısa listeden kendisi seçer.
"""

import math
import random
from dataclasses import dataclass

from rag_dedektifi.experience import Memory
from rag_dedektifi.lab import Experiment, Lab
from rag_dedektifi.variations import COMPONENTS

LISTED_COMPONENTS = 3  # kısa listedeki en çok bozulma deneyi; düzeltmelerin hepsi ayrıca girer


@dataclass(frozen=True)
class Candidate:
    """Yapılabilir ve henüz yapılmamış bir deney."""

    arm: str  # deneyin sınadığı bozulma ya da düzeltme; ödül ona yazılır
    components: tuple[str, ...]
    fixes: tuple[str, ...] = ()


def worst_without(lab: Lab, fix: str) -> Experiment | None:
    """`fix` henüz denenmemiş olan en kayıplı deney."""
    plain = [e for e in lab.experiments if not e.fixes and lab.find(e.components, [fix]) is None]
    return max(plain, key=lambda e: len(e.lost), default=None)


class Planner:
    """Kollar bozulmalar ve düzeltmelerdir.

    Bir bozulma önce tek başına, sonra o ana dek en çok kayıp veren uyumlu bozulmayla birlikte;
    bir düzeltme, denenmediği en kayıplı deneyde sınanır. Hafıza yalnızca ilk turun sırasını
    belirler; sonrasında kararı bu sistemin sonuçları verir.
    """

    def __init__(self, lab: Lab, rng: random.Random, memory: Memory | None = None) -> None:
        self._lab = lab
        arms = list(COMPONENTS) + list(lab.allowed_fixes)
        rng.shuffle(arms)
        if memory:
            fixes = [arm for arm in arms if arm not in COMPONENTS]
            arms = memory.order_components([arm for arm in arms if arm in COMPONENTS]) + fixes
        self._rewards: dict[str, list[float]] = {arm: [] for arm in arms}
        self._closed: set[str] = set()

    def _ranked_arms(self) -> list[str]:
        pulls = sum(len(values) for values in self._rewards.values())

        def score(arm: str) -> float:
            values = self._rewards[arm]
            if not values:
                # Düzeltme ancak ortada bir kayıp varsa denenebilir.
                return math.inf if arm in COMPONENTS else 1e6
            return sum(values) / len(values) + math.sqrt(2 * math.log(pulls) / len(values)) / 4

        return sorted(self._rewards, key=score, reverse=True)

    def _candidate(self, arm: str) -> Candidate | None:
        """Kolun şu an yapılabilecek deneyi; yoksa None."""
        if arm not in COMPONENTS:
            target = worst_without(self._lab, arm)
            options = [Candidate(arm, target.components, (arm,))] if target else []
        elif not self._rewards[arm]:
            options = [Candidate(arm, (arm,))]
        else:
            partners = [name for name in COMPONENTS if name != arm and self._rewards[name]]
            partners.sort(key=lambda name: -max(self._rewards[name]))
            options = [Candidate(arm, (arm, name)) for name in partners]
        return next((c for c in options if self._lab.is_open(c.components, c.fixes)), None)

    def best(self) -> Candidate | None:
        """Puanı en yüksek deney. Önerisi kalmayan kol bir daha açılmaz."""
        for arm in self._ranked_arms():
            if arm not in self._closed:
                if candidate := self._candidate(arm):
                    return candidate
                self._closed.add(arm)
        return None

    def shortlist(self) -> list[Candidate]:
        """En yüksek puanlı birkaç bozulma ile denenebilen bütün düzeltmeler, puan sırasıyla."""
        chosen, components = [], 0
        for arm in self._ranked_arms():
            if arm in COMPONENTS and components == LISTED_COMPONENTS:
                continue
            if candidate := self._candidate(arm):
                chosen.append(candidate)
                components += arm in COMPONENTS
        return chosen

    def run(self, candidate: Candidate) -> Experiment:
        experiment = self._lab.run(candidate.components, candidate.fixes)
        if candidate.fixes:
            reward = max(0.0, experiment.net / experiment.total)
        else:
            reward = len(experiment.lost) / experiment.total
        self._rewards[candidate.arm].append(reward)
        return experiment
