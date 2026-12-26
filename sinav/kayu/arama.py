import sys

sys.path.insert(0, "asistan")
from ara import asamalar, indeksi_yukle  # noqa: E402

PARCALAR, _ = indeksi_yukle()


def sayfa(parca):
    return f"{parca['dosya']}#{parca['sayfa']}"


def parcalar():
    return [(sayfa(p), p["metin"]) for p in PARCALAR]


def ara(soru, limit):
    return [sayfa(PARCALAR[no]) for no, _ in asamalar(soru)["4. RERANKER"]]
