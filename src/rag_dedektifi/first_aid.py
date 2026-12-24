"""İlk yardım asistanının belgelerinden corpus.jsonl üretir.

Belgeler kaynak kurumların metinlerine dayandığı için bu depoda tutulmaz.
Sabit bir commit kullanılır; belge değişirse soru eşleşmeleri sessizce kaymaz.
"""

import json
import re
import subprocess
from pathlib import Path

SOURCE_URL = "https://github.com/dildasoftware/afet-ani-cevrimdisi-ilk-yardim"
SOURCE_COMMIT = "b856fa1250bc3f926223df0a302da6eb61cc8f03"

_STEP = re.compile(r"^\s*(\d+)\.\s+", re.MULTILINE)
_ATTRIBUTION = re.compile(r"^Kaynak:.*", re.MULTILINE | re.DOTALL)


def split_steps(markdown: str) -> tuple[str, list[tuple[int, str]]]:
    """Belgeyi başlığa ve (adım numarası, metin) listesine böler; kaynakça atılır."""
    title = next(line for line in markdown.splitlines() if line.startswith("# "))[2:].strip()
    body = _ATTRIBUTION.sub("", markdown)
    marks = list(_STEP.finditer(body))
    ends = [mark.start() for mark in marks[1:]] + [len(body)]
    steps = [
        (int(mark.group(1)), " ".join(body[mark.end() : end].split()))
        for mark, end in zip(marks, ends, strict=True)
    ]
    return title, steps


def fetch_source(folder: Path) -> None:
    """Asistanın deposunu sabit commit'te `folder` içine indirir."""

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=folder, check=True)

    folder.mkdir(parents=True, exist_ok=True)
    git("init", "--quiet")
    git("fetch", "--quiet", "--depth", "1", SOURCE_URL, SOURCE_COMMIT)
    git("checkout", "--quiet", "FETCH_HEAD")


def write_corpus(source: Path, output: Path) -> int:
    """Belgeleri okur, parçaları `output` dosyasına yazar ve sayısını döndürür."""
    rows = []
    for path in sorted((source / "data" / "documents").glob("*/*.md"), key=lambda p: p.name):
        title, steps = split_steps(path.read_text(encoding="utf-8"))
        rows += [
            {"_id": f"{path.stem}#{number}", "title": title, "text": text} for number, text in steps
        ]
    if not rows:
        raise FileNotFoundError(f"{source}: data/documents altında belge yok")
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(row, ensure_ascii=False) for row in rows]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return len(rows)
