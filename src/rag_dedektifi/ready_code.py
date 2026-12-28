"""İşe yaradığı ölçülen düzeltmeleri, kullanıcının projesine koyabileceği tek dosya olarak yazar.

Dosya elle yazılmış bir kopya değildir: ölçümü yapan sınıfların kaynağından üretilir, böylece
ikisi birbirinden ayrılamaz. Ek paket istemez; bu aracı da içe aktarmaz.
"""

import ast
from collections.abc import Collection, Sequence
from pathlib import Path

from rag_dedektifi.fixes import SpellingRepair, StretchedLetters, WordJoiner, WordSplitter, plan
from rag_dedektifi.lab import VERIFY_SEEDS, Finding, FixEffect, Lab, Verdict

NAME = "duzeltme.py"
_NEEDS = {
    SpellingRepair: ("_LETTERS", "_one_edit_away", "_missing_or_swapped", "_distance"),
    StretchedLetters: (),
    WordJoiner: (),
    WordSplitter: (),
}
_HEADER = '''"""Soruyu aramadan önce düzeltir: {names}

RAG Dedektifi'nin bu projede ölçtüğü kodun aynısı (MIT, https://github.com/dildasoftware/rag-dedektifi).
Ek paket istemez; Python 3.9 ve üstü yeter. Kullanımı:

    from duzeltme import Duzeltici

    duzelt = Duzeltici(metinler)       # aranan bütün parçaların metni; bir kez kurulur
    sonuclar = arama(duzelt(soru))

Belgeleriniz değişince Duzeltici'yi yeniden kurun: kelimeleri onlardan öğrenir.
"""

import os
import re
import unicodedata
from collections import Counter
from collections.abc import Collection
'''


def proven(findings: Sequence[Finding], verdicts: Sequence[Verdict]) -> dict[str, list[Finding]]:
    """Kendi yazım hatasını onardığı doğrulanan düzeltmeler ve onardıkları açıklar."""
    works: dict[str, list[Finding]] = {}
    for finding, verdict in zip(findings, verdicts, strict=True):
        if finding.fixes and verdict.is_confirmed and verdict.fix_repairs:
            works.setdefault(finding.fixes[0], []).append(finding)
    return works


def together(
    lab: Lab, works: dict[str, list[Finding]]
) -> tuple[tuple[str, ...], list[tuple[Finding, FixEffect, float]]]:
    """Düzeltmelerin birlikte etkisi. Düzeltmeler tek tek ölçülmüştü; birbirini bozabilirler.

    Birleşim, açıkların birinde bile işe yaramaz hale gelirse yalnızca en çok açığı onaran verilir.
    """
    names = tuple(name for name in lab.allowed_fixes if name in works)
    weak = list(dict.fromkeys(f.components for found in works.values() for f in found))

    def measure(fixes: tuple[str, ...], components: Collection[tuple[str, ...]]) -> list:
        verdicts = [
            (Finding(c, fixes), lab.verify(Finding(c, fixes), VERIFY_SEEDS[:2])) for c in components
        ]
        return [(finding, v.fix, v.loss) for finding, v in verdicts if v.fix_works]

    results = measure(names, weak)
    if len(results) == len(weak) or len(names) == 1:
        return names, results
    best = max(names, key=lambda name: len(works[name]))
    return (best,), measure((best,), [f.components for f in works[best]])


def _pieces(module: str) -> dict[str, str]:
    """Modülün en üst düzeyindeki her adın kaynak kodu."""
    source = Path(__file__).with_name(module).read_text(encoding="utf-8")
    pieces = {}
    for node in ast.parse(source).body:
        text = ast.get_source_segment(source, node)
        if isinstance(node, ast.Assign):
            pieces[node.targets[0].id] = text
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            pieces[node.name] = text
    return pieces


def write_code(fixes: Collection[str]) -> str:
    """Verilen düzeltmeleri, araçtakiyle aynı sırada uygulayan bağımsız Python dosyası."""
    steps = plan(fixes)
    text, code = _pieces("text.py"), _pieces("fixes.py")
    wanted = {"_WORD", "_SMALL_WORDS", "_FOLDED_SMALL"}
    for kind, _ in steps:
        if kind is not None:
            wanted |= {kind.__name__, *_NEEDS[kind]}
    if not any(kind for kind, _ in steps):
        wanted = set()
    # text.py'deki _WORD başka bir desen; yalnızca harf çeviren işlevler alınır.
    parts = [text[name] for name in ("_TURKISH_LOWER", "_ASCII", "lower_tr", "fold")]
    parts += [piece for name, piece in code.items() if name in wanted]
    calls = [
        "lower_tr" if kind is None else f"{kind.__name__}(metinler{options})"
        for kind, options in (
            (kind, "".join(f", {name}=True" for name, on in flags.items() if on))
            for kind, flags in steps
        )
    ]
    listed = ",\n            ".join(calls)
    parts.append(
        "class Duzeltici:\n"
        '    """Soruyu, ölçülen düzeltmelerden sırayla geçirir."""\n\n'
        "    def __init__(self, metinler):\n"
        "        metinler = list(metinler)\n"
        f"        self._adimlar = [\n            {listed},\n        ]\n\n"
        "    def __call__(self, soru):\n"
        "        for adim in self._adimlar:\n"
        "            soru = adim(soru)\n"
        "        return soru"
    )
    return _HEADER.format(names=", ".join(fixes)) + "\n\n" + "\n\n\n".join(parts) + "\n"


def save_code(folder: Path, fixes: Collection[str]) -> Path:
    """Var olan farklı dosyanın üstüne yazmaz: projede kullanılıyor olabilir."""
    path, code = folder / NAME, write_code(fixes)
    if path.exists() and path.read_text(encoding="utf-8") != code:
        path = folder / "duzeltme_yeni.py"
    path.write_text(code, encoding="utf-8")
    return path
