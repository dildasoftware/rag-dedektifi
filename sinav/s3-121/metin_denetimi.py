"""Kanunlar burada da soruların yazıldığı parçalara mı bölünüyor? Bölünmüyorsa ölçüm durur."""

import hashlib
import json

import arama

BEKLENEN = "33203eef017243ef40835be536e25844761d9a3724fde838f05eb2cb1e931770"

metin = json.dumps(arama.parcalar(), ensure_ascii=False)
if hashlib.sha256(metin.encode()).hexdigest() != BEKLENEN:
    raise SystemExit("Parçalar, soruların yazıldığı parçalardan farklı; ölçüm yapılmaz.")
print("parçalar soruların yazıldığı parçalarla birebir aynı")
