# Projenin kendi sınıfı (AnayasaRAG) kullanılıyor: backend/rag.py, compression_retriever.
import json
import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, ".")


@cache
def parcalar():
    """_create_db içindeki bölme kuralı. Projenin dizinine metin_denetimi.py bakar."""
    veri = json.loads(Path("data/constitution.json").read_text(encoding="utf-8"))
    hepsi = {}
    for kisim in veri.get("structure", {}).get("parts", []):
        for madde in kisim.get("articles", []):
            icerik, baslik = madde.get("content", ""), madde.get("title", "")
            if any(s in icerik for s in ("Mülga:", "TABLO", "Yürürlüğe Giriş Tarihi")):
                continue
            for sira, fikra in enumerate(icerik.split("\n"), 1):
                if len(fikra.strip()) >= 20:
                    # Geçici maddelerin numarası asıl maddelerle çakışıyor; sıra no'su ayırıyor.
                    metin = f"{baslik}, Fıkra {sira}: {fikra.strip()}"
                    hepsi[f"{len(hepsi) + 1}-m{madde.get('id', '')}-f{sira}"] = metin
    return hepsi


@cache
def proje():
    from backend.rag import AnayasaRAG

    return AnayasaRAG()


@cache
def adlar():
    return {metin: ad for ad, metin in parcalar().items()}


def ara(soru, limit):
    sonuc = proje().compression_retriever.invoke(soru)[:limit]
    return [(adlar()[d.page_content], float(d.metadata["relevance_score"])) for d in sonuc]
