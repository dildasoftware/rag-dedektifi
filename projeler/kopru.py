"""Dış projenin ortamında çalışan köprünün ortak kısmı. Yalnızca standart kütüphane kullanır.

Anlaşma: src/rag_dedektifi/external.py
"""

import json
import os
import sys


def calistir(ara):
    """`ara(soru, limit)` işlevini, girdiden gelen her satır için çağırır.

    `ara`, en iyiden başlayarak (parça kimliği, puan) çiftleri vermelidir.
    """
    for satir in sys.stdin:
        istek = json.loads(satir)
        try:
            sonuclar = [[str(k), float(p)] for k, p in ara(istek["soru"], istek["limit"])]
            cevap = {"sonuclar": sonuclar}
        except Exception as hata:
            cevap = {"hata": f"{type(hata).__name__}: {hata}"}
        _cikti.write(json.dumps(cevap) + "\n")
        _cikti.flush()


# Proje ekrana yazı basarsa cevaplara karışmasın: asıl çıktı ayrılır, print hata çıktısına gider.
_cikti = os.fdopen(os.dup(1), "w", encoding="ascii")
os.dup2(2, 1)
# Windows'ta varsayılan kodlama Türkçe harf basan projeyi çökertir.
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.getcwd())  # projenin kendi modülleri
