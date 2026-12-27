"""Metinler burada da soruların yazıldığı parçalara mı bölünüyor? Bölünmüyorsa ölçüm durur."""

import hashlib
import json

import arama

BEKLENEN = "2e505a421bd7d927cdbaa859c51d6ca8e20b57bd7658b8ac809b982617495548"

parcalar = arama.parcalar()
ozet = hashlib.sha256(json.dumps(parcalar, ensure_ascii=False).encode()).hexdigest()
uzun = sum(len(metin.split()) >= 20 for metin in parcalar.values())
print(f"{len(parcalar)} parça, {uzun} tanesi 20 kelime ve üstü; özet {ozet}")
if ozet != BEKLENEN:
    raise SystemExit("Parçalar, soruların yazıldığı parçalardan farklı; ölçüm yapılmaz.")
