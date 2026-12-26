from src.core import bm25_retriever as proje
from src.core.helper import load_chunks

KANUN = "trafik_kanunu"
PARCALAR = load_chunks(KANUN)
# Depodaki hazır dizin bir pickle dosyası: açmak içindeki kodu çalıştırabilir. Dizin, projenin
# kendi işleviyle metinden yeniden kurulur.
DIZIN = proje.create_bm25_index(PARCALAR)
proje.load_bm25_index = lambda law_name: (DIZIN, PARCALAR)


def parcalar():
    return {p["chunk_id"]: p["text"] for p in PARCALAR}


def ara(soru, limit):
    return proje.retriever(soru, KANUN, limit)
