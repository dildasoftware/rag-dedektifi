"""Sınav adayını kolay yolla bağlar ve YALNIZCA düzgün yazımla dener.

    uv run python betikler/sinav_hazirla.py trafik

Adayın kodunu sabitlenmiş sürümde indirir, `dedektif/` dosyalarını koyar, projenin kendi ortamını
kurar ve `check` çalıştırır. Bozuk yazım kullanmaz. Projenin kodu değişmişse hata verir.
"""

import argparse
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def calistir(*komut: object, yer: Path = KOK) -> None:
    # Bizim sanal ortamımız projeninkinin yerine geçmesin.
    ortam = {ad: deger for ad, deger in os.environ.items() if ad != "VIRTUAL_ENV"}
    print("$", *komut, flush=True)
    subprocess.run([str(parca) for parca in komut], cwd=yer, env=ortam, check=True)


def degisen(proje: Path) -> str:
    komut = ["git", "status", "--porcelain", "--untracked-files=no"]
    return subprocess.run(komut, cwd=proje, check=True, capture_output=True, text=True).stdout


def hazirla(ad: str) -> Path:
    aday = KOK / "sinav" / ad
    bilgi = tomllib.loads((aday / "aday.toml").read_text(encoding="utf-8"))
    proje = KOK / "dis" / f"sinav-{ad}"
    if not proje.exists():
        proje.mkdir(parents=True)
        calistir("git", "init", "-q", yer=proje)
        calistir("git", "fetch", "-q", "--depth", 1, bilgi["kaynak"], bilgi["commit"], yer=proje)
        calistir("git", "checkout", "-q", bilgi["commit"], yer=proje)
    calistir("uv", "venv", "-q", "--allow-existing", "--python", "3.12", ".venv", yer=proje)
    python = proje / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    # copy: uv'nin ortak dosya bağlantılarını yeni nltk güvenlik gerekçesiyle açmıyor.
    kur = ["uv", "pip", "install", "-q", "--python", python, "--torch-backend", "cpu"]
    kur += ["--link-mode", "copy"]
    calistir(*kur, *bilgi["paketler"], yer=proje)
    calistir("uv", "pip", "freeze", "--python", python, yer=proje)
    for adim in bilgi["hazirla"]:
        calistir(python, *[parca.replace("{aday}", str(aday)) for parca in adim], yer=proje)

    klasor = proje / "dedektif"
    klasor.mkdir(exist_ok=True)
    shutil.copy(aday / "arama.py", klasor)
    if (aday / "sorular.csv").exists():  # 3. sınav: soruları biz yazdık
        shutil.copy(aday / "sorular.csv", klasor)
    elif not (aday / "sorular.py").exists():
        raise SystemExit(f"{ad}: proje kuruldu, soru dosyası henüz yok.")
    else:
        yazici = KOK / "sinav" / "soru_yaz.py"
        calistir(python, yazici, aday / "sorular.py", klasor / "sorular.csv", yer=proje)
    if fark := degisen(proje):
        raise SystemExit(f"{ad}: projenin dosyaları değişmiş:\n{fark}")
    return proje


if __name__ == "__main__":
    ayrac = argparse.ArgumentParser(description=__doc__)
    ayrac.add_argument("aday", choices=sorted(p.parent.name for p in KOK.glob("sinav/*/aday.toml")))
    calistir("uv", "run", "rag-dedektifi", "check", hazirla(ayrac.parse_args().aday))
