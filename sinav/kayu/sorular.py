import json
from pathlib import Path


def sorular():
    # noisy.json (projenin kendi bozuk yazım seti) bilerek okunmaz.
    for ad in ("dev", "test_locked"):
        for s in json.loads(Path(f"eval/{ad}.json").read_text(encoding="utf-8")):
            if not s.get("cevapsiz"):
                dogrular = [(s["beklenen_dosya"], s["beklenen_sayfa"])]
                dogrular += [(e["dosya"], e["sayfa"]) for e in s.get("ek_kabul") or []]
                yield s["soru"], [f"{dosya}#{sayfa}" for dosya, sayfa in dogrular]
