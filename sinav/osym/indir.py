"""Kılavuzları ÖSYM'den indirir; projenin yazdığı özetle (sha256) karşılaştırır."""

import hashlib
import urllib.request
from pathlib import Path

import yaml

hedef = Path("data/raw")
hedef.mkdir(parents=True, exist_ok=True)
for ad, bilgi in yaml.safe_load(Path("data/sources.yaml").read_text(encoding="utf-8")).items():
    if (hedef / ad).exists():
        continue
    istek = urllib.request.Request(bilgi["url"], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=120) as cevap:
        icerik = cevap.read()
    if hashlib.sha256(icerik).hexdigest() != bilgi["sha256"]:
        raise SystemExit(f"{ad}: dosya değişmiş, sayfa etiketleri geçersiz olabilir")
    (hedef / ad).write_bytes(icerik)
    print("indirildi:", ad)
