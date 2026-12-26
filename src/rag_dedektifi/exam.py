"""Son sınav: `kesif` sorularında bildirilen açıklar, hiç kullanılmamış sorularda da var mı?

Kurallar docs/son-sinav.md içinde. Burası yalnızca ölçer; karar betikler/son_sinav.py içinde.
"""

from collections.abc import Sequence

from rag_dedektifi.lab import Finding, Lab
from rag_dedektifi.variations import COMPONENTS


def measure(lab: Lab, findings_by_seed: dict[int, Sequence[Finding]]) -> dict:
    """Bütün tekil bozulmaların ve önerilen düzeltmelerin `lab` sorularındaki etkisi (oran)."""
    total = len(lab.found)
    losses = {name: lab.verify(Finding((name,))).loss / total for name in COMPONENTS}
    runs = [
        {
            "seed": seed,
            "acik": [f.components[0] for f in findings if len(f.components) == 1 and not f.fixes],
            "duzeltme": [
                {
                    "bozulma": f.components,
                    "duzeltme": f.fixes,
                    "net": lab.verify(f).fix.net / total,
                }
                for f in findings
                if f.fixes
            ],
        }
        for seed, findings in findings_by_seed.items()
    ]
    return {"soru": lab.query_count, "bulunan": total, "kayip": losses, "kosular": runs}
