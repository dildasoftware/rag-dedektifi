"""Kılavuzları ÖSYM'den indirir; projenin yazdığı özetle (sha256) karşılaştırır."""

import hashlib
import urllib.request
from pathlib import Path

import yaml

hedef = Path("data/raw")
hedef.mkdir(parents=True, exist_ok=True)
sorunlar = []
for ad, bilgi in yaml.safe_load(Path("data/sources.yaml").read_text(encoding="utf-8")).items():
    if (hedef / ad).exists():
        continue
    istek = urllib.request.Request(bilgi["url"], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=120) as cevap:
        icerik = cevap.read()
        degisme = cevap.headers.get("Last-Modified")
    if not icerik.startswith(b"%PDF"):
        sorunlar.append(f"{ad}: PDF gelmedi ({len(icerik)} bayt): {icerik[:120]!r}")
    elif hashlib.sha256(icerik).hexdigest() != bilgi["sha256"]:
        sorunlar.append(f"{ad}: özet farklı ({len(icerik)} bayt, son değişme: {degisme})")
    else:
        (hedef / ad).write_bytes(icerik)
        print("indirildi:", ad)
if sorunlar:
    raise SystemExit("\n".join(sorunlar))
