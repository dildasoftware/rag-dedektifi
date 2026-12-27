"""Yayımlanamayan soru dosyalarının özetini kaydeder. Kurallar: docs/ucuncu-sinav.md

    uv run python betikler/soru_kayit.py <proje adı> <sorular.csv>

Sorular başkalarının belgelerinden alıntı içerdiği için depoya konmaz; yalnızca dosyanın sha256
özeti yazılır. Ölçüm betikleri, özeti GitHub'daki kayıtta bulunmayan dosyada arama yapmaz.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

DEPO = Path(__file__).resolve().parent.parent
KAYIT = "sinav/ucuncu/kayit.json"


def ozet(yol):
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def gonderilmis(depo=DEPO):
    """GitHub'a gönderilmiş kayıttaki bütün özetler; yerelde kalan kayıt sayılmaz."""
    komut = ["git", "show", f"origin/main:{KAYIT}"]
    sonuc = subprocess.run(komut, cwd=depo, capture_output=True)
    if sonuc.returncode:
        return set()
    return {o for ozetler in json.loads(sonuc.stdout).values() for o in ozetler}


def kaydet(proje, sorular, depo=DEPO):
    """Özeti projenin listesine ekler. Eskiler silinmez: hangi dosyanın ne zaman girdiği görülür."""
    yol = depo / KAYIT
    kayit = json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else {}
    if (yeni := ozet(sorular)) not in kayit.setdefault(proje, []):
        kayit[proje].append(yeni)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(kayit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return yeni


if __name__ == "__main__":
    print(kaydet(sys.argv[1], Path(sys.argv[2])))
