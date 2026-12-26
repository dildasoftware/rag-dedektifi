"""Aracı yeni kurmuş bir kullanıcının yolunu baştan sona dener. Yalnızca standart kütüphane ister.

    python betikler/kurulum_dene.py          `rag-dedektifi` komutu kurulu olmalı

Klasör adında boşluk ve Türkçe harf var; soru dosyası Türkçe Excel'in kaydettiği gibi (cp1254 ve
noktalı virgül); projenin kendi sanal ortamı var. Kullanıcının bilgisayarı böyle olabilir.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ARAMA = """
KONULAR = "çığlık söğüt ırmak güğüm ölçü dağcı üşüme bağcı şarkı öğüt ışık çözüm".split()
# Her parça iki konunun birleşimi: Türkçe harfler gidince ikisi de tanınmaz.
METINLER = {
    f"m{n}": f"{konu} ile {KONULAR[(n + 1 + n // 12) % 12]}" for n, konu in enumerate(KONULAR * 3)
}


def bul(soru):
    print("arama başladı: ğüşıöç İ")  # ekrana yazı basan projeler bağlantıyı bozmamalı
    kelimeler = set(soru.lower().replace("?", "").split())
    puan = {k: len(kelimeler & set(m.lower().split())) for k, m in METINLER.items()}
    return sorted((k for k in puan if puan[k]), key=lambda k: -puan[k])
"""
KOPRU = """from benim_aramam import METINLER, bul


def parcalar():
    return METINLER


def ara(soru, limit):
    return bul(soru)[:limit]
"""


def calistir(*parcalar, yer, beklenen=0):
    """Komutu kullanıcının uçbirimindeki gibi çalıştırır; Python hatası görünmemeli."""
    ortam = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONUTF8")}
    print("$ rag-dedektifi", *parcalar, flush=True)
    sonuc = subprocess.run(["rag-dedektifi", *parcalar], cwd=yer, env=ortam, capture_output=True)
    cikti = (sonuc.stdout + sonuc.stderr).decode("utf-8")
    print(cikti, flush=True)
    if sonuc.returncode != beklenen or "Traceback" in cikti:
        sys.exit(f"HATA çıkış kodu {sonuc.returncode}, beklenen {beklenen}")
    return cikti


def bekle(kosul, mesaj):
    if not kosul:
        sys.exit(f"HATA {mesaj}")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with tempfile.TemporaryDirectory() as gecici:
        masaustu = Path(gecici) / "Masaüstü ödevi"
        masaustu.mkdir()

        calistir("--version", yer=masaustu)
        calistir("demo", yer=masaustu)
        rapor = (masaustu / "rag-dedektifi-ornek/dedektif/rapor.md").read_text("utf-8")
        bekle("DOĞRULANDI" in rapor, "örnekte bilinen açık raporda yok")

        proje = masaustu / "arama projem"
        proje.mkdir()
        (proje / "benim_aramam.py").write_text(ARAMA, encoding="utf-8")
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", proje / ".venv"], check=True)
        calistir("init", ".", yer=proje)
        bekle("doldurun" in calistir("check", ".", yer=proje, beklenen=1), "boş köprü anlatılmadı")
        (proje / "dedektif/arama.py").write_text(KOPRU, encoding="utf-8")
        konular = "çığlık söğüt ırmak güğüm ölçü dağcı üşüme bağcı şarkı öğüt ışık çözüm".split()
        satirlar = [
            f"{k} {konular[(n + 1 + n // 12) % 12]} nerede?;m{n}" for n, k in enumerate(konular * 2)
        ]
        tablo = "soru;dogru\r\n" + "\r\n".join(satirlar) + "\r\n"
        (proje / "dedektif/sorular.csv").write_bytes(tablo.encode("cp1254"))
        bekle(
            "24 / 24" in calistir("check", ".", yer=proje), "Excel dosyasındaki sorular bulunmadı"
        )
        # Kullanıcı başka bir klasördeyken de çalışmalı.
        calistir("inspect", str(proje), "--max-searches", "400", yer=masaustu)
        bulgular = json.loads((proje / "dedektif/rapor.json").read_text("utf-8"))
        dogrulanan = {b["bozulma"][0] for b in bulgular if b["karar"] == "DOĞRULANDI"}
        bekle("ascii" in dogrulanan, f"Türkçe harfe bağımlı aramanın açığı çıkmadı: {dogrulanan}")
    print("Kurulum yolu baştan sona çalışıyor.")


if __name__ == "__main__":
    main()
