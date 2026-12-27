"""Makaleler burada da soruların yazıldığı parçalara mı bölünüyor? Bölünmüyorsa ölçüm durur."""

import hashlib
import json

import arama

BEKLENEN = "4af92a2fbd4c8824aede69f35ef8c611bc06686d97c728aba23cf2b28c1f4cc4"

metin = json.dumps(arama.parcalar(), ensure_ascii=False)
if hashlib.sha256(metin.encode()).hexdigest() != BEKLENEN:
    raise SystemExit("Parçalar, soruların yazıldığı parçalardan farklı; ölçüm yapılmaz.")
print("parçalar soruların yazıldığı parçalarla birebir aynı")
