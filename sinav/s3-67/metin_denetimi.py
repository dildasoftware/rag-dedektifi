"""Kitapçık burada da soruların yazıldığı parçalara mı bölünüyor? Bölünmüyorsa ölçüm durur."""

import hashlib
import json

import arama

BEKLENEN = "a75b1ef3ba9bc9cf63c00c039fcb86ba888ee7f1291ab8528db55c43425d7dae"

metin = json.dumps(arama.parcalar(), ensure_ascii=False)
if hashlib.sha256(metin.encode()).hexdigest() != BEKLENEN:
    raise SystemExit("Parçalar, soruların yazıldığı parçalardan farklı; ölçüm yapılmaz.")
print("parçalar soruların yazıldığı parçalarla birebir aynı")
