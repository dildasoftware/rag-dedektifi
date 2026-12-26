"""Dış projenin kendi Python'unda çalışan taraf. Yalnızca standart kütüphane kullanır.

Anlaşma: external.py. İki kullanımı var: `projeler/` altındaki köprüler `calistir` işlevini
çağırır; kullanıcının kendi projesinde ise bu dosya, `dedektif/arama.py` yoluyla doğrudan çalışır.
"""

import importlib.util
import json
import os
import sys


def _ayir_cikti():
    """Proje ekrana yazı basarsa cevaplara karışmasın: print hata çıktısına gider."""
    cikti = os.fdopen(os.dup(1), "w", encoding="ascii")
    os.dup2(2, 1)
    # Windows'ta varsayılan kodlama Türkçe harf basan projeyi çökertir.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    return cikti


def _sirala(sonuclar):
    """[(kimlik, puan), ...] ya da yalnızca [kimlik, ...]; en iyiden başlayarak."""
    satirlar = []
    for sira, sonuc in enumerate(sonuclar):
        if isinstance(sonuc, (str, int)):
            sonuc = (sonuc, -sira)
        kimlik, puan = sonuc
        satirlar.append([str(kimlik), float(puan)])
    return satirlar


def _topla(parcalar):
    """{kimlik: metin} ya da [(kimlik, metin), ...]; aynı kimliğin metinleri birleştirilir."""
    ciftler = parcalar.items() if isinstance(parcalar, dict) else parcalar
    metinler = {}
    for kimlik, metin in ciftler:
        metinler.setdefault(str(kimlik), []).append(str(metin))
    return {kimlik: "\n".join(metin) for kimlik, metin in metinler.items()}


def calistir(ara, parcalar=None):
    """`ara(soru, limit)` işlevini, girdiden gelen her satır için çağırır."""
    for satir in sys.stdin:
        istek = json.loads(satir)
        try:
            if "parcalar" in istek:
                cevap = {"parcalar": _topla(parcalar())}
            else:
                cevap = {"sonuclar": _sirala(ara(istek["soru"], istek["limit"]))}
        except Exception as hata:
            cevap = {"hata": f"{type(hata).__name__}: {hata}"}
        _cikti.write(json.dumps(cevap) + "\n")
        _cikti.flush()


_cikti = _ayir_cikti()

if __name__ == "__main__":
    dosya = sys.argv[1]
    sys.path[0] = os.path.dirname(dosya)  # bizim modüllerimiz projeninkileri gölgelemesin
    sys.path.insert(0, os.getcwd())  # projenin kendi modülleri
    # Gerçek bir modül gibi yüklenir: dosyadaki sınıflar da çalışsın.
    tanim = importlib.util.spec_from_file_location("dedektif_arama", dosya)
    modul = sys.modules["dedektif_arama"] = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    if eksik := [ad for ad in ("parcalar", "ara") if not callable(getattr(modul, ad, None))]:
        sys.exit(f"{dosya} içinde şu işlev yok: {', '.join(eksik)}")
    calistir(modul.ara, modul.parcalar)
