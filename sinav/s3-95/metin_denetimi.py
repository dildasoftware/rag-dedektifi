"""Metinler burada da soruların yazıldığı parçalara mı bölünüyor? Bölünmüyorsa ölçüm durur."""

import hashlib
import json

import arama

BEKLENEN = None  # sorular yazılmadan önce doldurulur

parcalar = arama.parcalar()
ozet = hashlib.sha256(json.dumps(parcalar, ensure_ascii=False).encode()).hexdigest()
uzun = sum(len(metin.split()) >= 20 for metin in parcalar.values())
print(f"{len(parcalar)} parça, {uzun} tanesi 20 kelime ve üstü; özet {ozet}")
if BEKLENEN and ozet != BEKLENEN:
    raise SystemExit("Parçalar, soruların yazıldığı parçalardan farklı; ölçüm yapılmaz.")
