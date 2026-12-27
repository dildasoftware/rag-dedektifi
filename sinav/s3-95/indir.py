"""Projenin indirme betiğindeki sabit sürümlerden gerekenleri indirir, özetlerini denetler.

Mevzuat kaynağı bu aramada kullanılmıyor; proje de onu ertelemiş.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from download_data import RAW, SOURCES, sha256
from huggingface_hub import snapshot_download

kayit = {k["name"]: k["files"] for k in json.loads(Path("data/MANIFEST.json").read_text("utf-8"))}
for kaynak in SOURCES:
    if kaynak["name"] not in ("ragturk", "tokenizer"):
        continue
    hedef = RAW / kaynak["name"]
    secenek = {k: kaynak[k] for k in ("repo_id", "repo_type", "revision", "allow_patterns")}
    snapshot_download(**secenek, local_dir=hedef)
    dosyalar = kayit[kaynak["name"]]
    farkli = [ad for ad, ozet in dosyalar.items() if sha256(hedef / ad) != ozet]
    if farkli:
        raise SystemExit(f"{kaynak['name']}: {len(farkli)} dosya projenin kaydından farklı")
    print(f"{kaynak['name']}: {len(dosyalar)} dosya, özetler projenin kaydıyla aynı")
