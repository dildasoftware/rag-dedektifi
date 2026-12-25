"""Deneyim hafızası: önceki sistemlerde ölçülmüş zayıflıklar ve düzeltmeler.

Her sistem için tek bir JSON dosyası tutulur. Yalnızca oranlar saklanır; soru, belge veya
dil modelinin yorumu saklanmaz. Kaybı olmayan bozulmalar da yazılır: "burada sorun çıkmadı" da
bir deneyimdir.
"""

import json
from collections.abc import Collection, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean

from rag_dedektifi.lab import MIN_EFFECT, MIN_LOSS, Finding, Lab
from rag_dedektifi.variations import COMPONENTS

KINDS = ("kelime", "anlamsal", "hibrit")
# Öğrenme, araştırma ve doğrulama seed'leri birbirinden ayrıdır.
LEARN_SEEDS = range(2001, 2006)


@dataclass(frozen=True)
class Experience:
    dataset: str
    search: str
    kind: str  # KINDS içinden
    questions: int  # oranların paydası: temiz yazımda bulunan soru sayısı
    losses: dict[str, float]  # bozulma → kaybedilen soruların oranı
    fixes: dict[str, dict[str, float]]  # bozulma → düzeltme → net etkinin oranı


def learn(lab: Lab, dataset: str, search: str, kind: str) -> Experience:
    """Bir sistemi baştan sona ölçer: bütün tekil bozulmalar, kayıp varsa bütün düzeltmeler."""
    total = len(lab.found)
    losses, fixes = {}, {}
    for component in COMPONENTS:
        loss = lab.verify(Finding((component,), (), ""), LEARN_SEEDS).loss / total
        losses[component] = round(loss, 4)
        if loss >= MIN_EFFECT:
            effects = {
                fix: lab.verify(Finding((component,), (fix,), ""), LEARN_SEEDS).fix.net / total
                for fix in lab.allowed_fixes
            }
            fixes[component] = {fix: round(net, 4) for fix, net in effects.items()}
    return Experience(dataset, search, kind, total, losses, fixes)


def save(experience: Experience, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{experience.dataset}-{experience.search}.json"
    path.write_text(json.dumps(asdict(experience), ensure_ascii=False, indent=2), "utf-8")
    return path


class Memory:
    """Bir hedef sistem için kullanılabilecek deneyimler."""

    def __init__(self, experiences: Sequence[Experience]) -> None:
        self.experiences = list(experiences)

    @classmethod
    def load(cls, folder: Path, target: str, kind: str) -> "Memory":
        """Hedefin kendi veri setinden gelen hiçbir deneyim yüklenmez: o, kopya çekmek olurdu.

        Aynı türde (kelime, anlamsal...) deneyim varsa yalnızca onlar kullanılır.
        """
        rows = [Experience(**json.loads(p.read_text("utf-8"))) for p in sorted(folder.glob("*"))]
        others = [row for row in rows if row.dataset != target]
        return cls([row for row in others if row.kind == kind] or others)

    def loss(self, component: str) -> float:
        """Bu bozulmanın önceki sistemlerdeki ortalama kayıp oranı."""
        return mean([e.losses.get(component, 0.0) for e in self.experiences] or [0.0])

    def fix_net(self, component: str, fix: str) -> float | None:
        """Düzeltmenin bu bozulmadaki ortalama net etkisi; hiç denenmediyse None."""
        seen = [
            e.fixes[component][fix] for e in self.experiences if fix in e.fixes.get(component, {})
        ]
        return mean(seen) if seen else None

    def describe(self) -> str:
        """Deneyimin ajana gösterilen özeti, en çok kayıp vermiş bozulmadan başlayarak."""
        lines = []
        for name in self.order_components(COMPONENTS):
            seen = [e.losses[name] for e in self.experiences if name in e.losses]
            bad = sum(loss >= MIN_LOSS for loss in seen)
            text = f"- {name}: {len(seen)} sistemin {bad} tanesinde belirgin kayıp"
            text += f" (ortalama %{100 * self.loss(name):.0f})"
            effects = {}
            for e in self.experiences:
                for fix, net in e.fixes.get(name, {}).items():
                    effects.setdefault(fix, []).append(net >= MIN_EFFECT)
            if bad and effects:
                tried = [f"{f} {sum(ok)}/{len(ok)} sistemde" for f, ok in effects.items()]
                text += "; işe yarayan düzeltme: " + ", ".join(tried)
            lines.append(text)
        return "\n".join(lines)

    def order_components(self, names: Collection[str]) -> list[str]:
        """En çok kayıp vermiş olandan en aza; eşitlikte verilen sıra korunur."""
        return sorted(names, key=lambda name: -self.loss(name))

    def order_fixes(self, component: str, names: Collection[str]) -> list[str]:
        return sorted(names, key=lambda name: -(self.fix_net(component, name) or 0.0))
