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
        loss = lab.verify(Finding((component,), ()), LEARN_SEEDS).loss / total
        losses[component] = round(loss, 4)
        if loss >= MIN_EFFECT:
            effects = {
                fix: lab.verify(Finding((component,), (fix,)), LEARN_SEEDS).fix.net / total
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

        Kelime araması yalnızca kelime aramalarından, modelli arama (anlamsal ya da hibrit)
        yalnızca modelli aramalardan öğrenir; hiç yoksa hepsi kullanılır.
        """
        rows = [Experience(**json.loads(p.read_text("utf-8"))) for p in sorted(folder.glob("*"))]
        others = [row for row in rows if row.dataset != target]
        return cls([r for r in others if (r.kind == "kelime") == (kind == "kelime")] or others)

    def loss(self, component: str) -> float:
        """Bu bozulmanın önceki sistemlerdeki ortalama kayıp oranı."""
        return mean([e.losses.get(component, 0.0) for e in self.experiences] or [0.0])

    def fix_net(self, component: str, fix: str) -> float | None:
        """Düzeltmenin bu bozulmadaki ortalama net etkisi; hiç denenmediyse None."""
        seen = [
            e.fixes[component][fix] for e in self.experiences if fix in e.fixes.get(component, {})
        ]
        return mean(seen) if seen else None

    def component_note(self, name: str) -> str:
        """Bir bozulmanın geçmişi, ajana gösterilen kısa not olarak."""
        seen = [e.losses[name] for e in self.experiences if name in e.losses]
        bad = sum(loss >= MIN_LOSS for loss in seen)
        return f"önceki {len(seen)} sistemin {bad} tanesinde belirgin kayıp"

    def fix_note(self, fix: str) -> str:
        """Bir düzeltmenin geçmişte hangi bozulmalarda işe yaradığı."""
        worked = []
        for name in self.order_components(COMPONENTS):
            nets = [e.fixes[name][fix] for e in self.experiences if fix in e.fixes.get(name, {})]
            if good := sum(net >= MIN_EFFECT for net in nets):
                worked.append(f"{name} ({good}/{len(nets)} sistem)")
        if not worked:
            return "önceki sistemlerde işe yaradığı görülmedi"
        return "önceki sistemlerde işe yaradığı bozulmalar: " + ", ".join(worked)

    def order_components(self, names: Collection[str]) -> list[str]:
        """En çok kayıp vermiş olandan en aza; eşitlikte verilen sıra korunur."""
        return sorted(names, key=lambda name: -self.loss(name))

    def order_fixes(self, component: str, names: Collection[str]) -> list[str]:
        return sorted(names, key=lambda name: -(self.fix_net(component, name) or 0.0))
