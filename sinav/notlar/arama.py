from pathlib import Path

from src.loader import load_notes
from src.retriever import retrieve


def ad(kaynak):
    return Path(kaynak).stem


def parcalar():
    return {ad(belge.source): belge.text for belge in load_notes()}


def ara(soru, limit):
    return list(dict.fromkeys(ad(parca.source) for parca, _ in retrieve(soru)))[:limit]
