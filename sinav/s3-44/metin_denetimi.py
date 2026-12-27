"""İnen kanun metinleri, soruların yazıldığı metinlerle aynı mı? Kanun değiştiyse ölçüm durur."""

import hashlib
from pathlib import Path

BEKLENEN = "d1277b5114766335eddf29295caa4c956de0c031624ee749d4fb116c36b41f7f"

ozet = hashlib.sha256()
for dosya in sorted(Path("data/chunks").glob("*.jsonl")):
    if dosya.stem.isdecimal():
        ozet.update(dosya.read_bytes())
if ozet.hexdigest() != BEKLENEN:
    raise SystemExit("Kanun metinleri, soruların yazıldığı günden farklı; ölçüm yapılmaz.")
print("kanun metinleri soruların yazıldığı metinlerle birebir aynı")
