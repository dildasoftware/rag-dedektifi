"""Parçalar, soruların yazılacağı parçalar mı ve projenin kendi dizinindekilerle aynı mı?"""

import hashlib
import json

import arama

BEKLENEN = "67988e2154e66a43d1337f9bb2025ea3d79e573790e835e55b20740a8241ef9c"

parcalar = arama.parcalar()
ozet = hashlib.sha256(json.dumps(parcalar, ensure_ascii=False).encode()).hexdigest()
uzun = sum(len(m.split()) >= 20 for m in parcalar.values())
print(f"{len(parcalar)} parça, {uzun} tanesi 20 kelime ve üstü; özet {ozet}")
if ozet != BEKLENEN:
    raise SystemExit("Parçalar beklenenden farklı; ölçüm yapılmaz.")
if sorted(d.page_content for d in arama.proje().bm25_retriever.docs) != sorted(parcalar.values()):
    raise SystemExit("Projenin dizinindeki parçalar farklı; ölçüm yapılmaz.")
print("projenin dizini aynı parçaları içeriyor")
