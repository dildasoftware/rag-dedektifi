import json
import runpy
from pathlib import Path

# Bu konular bağlı bir projede (turkish-rag-eval) de var; soruları sınava girmez.
ORTAK = {
    "wikipedia_ankara_muharebesi.md",
    "wikipedia_fotosentez.md",
    "wikipedia_van_golu.md",
}


def sorular():
    parcalar = runpy.run_path(str(Path(__file__).with_name("arama.py")))["parcalar"]()
    duz = {kimlik: " ".join(metin.split()) for kimlik, metin in parcalar.items()}
    kaynak = Path("degerlendirme/acik/sorular.json")
    for s in json.loads(kaynak.read_text(encoding="utf-8")):
        if s["belge"] in ORTAK or not s.get("kanit"):
            continue
        # Projenin kuralı: doğru belgeden gelen ve kanıt metnini içeren parça doğrudur.
        kanit = " ".join(s["kanit"].split())
        yield (
            s["soru"],
            [k for k, m in duz.items() if k.startswith(s["belge"] + "#") and kanit in m],
        )
