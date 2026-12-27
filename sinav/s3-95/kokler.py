"""Belgelerdeki her kelimenin kökünü projenin kök bulucusuyla bir kez hesaplar.

Kök bulma yavaş ve arama programı birkaç kez başlatılıyor. Sonuç aynıdır, yalnızca beklenmez.
"""

import json
import time

import arama

bas = time.monotonic()
bulucu = arama.cozumleyici()
for metin in arama.parcalar().values():
    bulucu(metin)
arama.KOKLER.parent.mkdir(parents=True, exist_ok=True)
arama.KOKLER.write_text(json.dumps(bulucu._cache, ensure_ascii=False), encoding="utf-8")
print(f"{len(bulucu._cache)} kelimenin kökü {time.monotonic() - bas:.0f} saniyede bulundu")
