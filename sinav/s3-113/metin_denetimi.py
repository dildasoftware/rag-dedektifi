"""Belgeler burada da soruların yazıldığı parçalara mı bölünüyor? Bölünmüyorsa ölçüm durur."""

import hashlib
import json

import arama

BEKLENEN = "0873cab1bd6bd605dfcff23af92acb18336d72f7f3430acacd8c50a590a9f112"

metin = json.dumps(arama.parcalar(), ensure_ascii=False)
if hashlib.sha256(metin.encode()).hexdigest() != BEKLENEN:
    raise SystemExit("Parçalar, soruların yazıldığı parçalardan farklı; ölçüm yapılmaz.")
print("parçalar soruların yazıldığı parçalarla birebir aynı")
