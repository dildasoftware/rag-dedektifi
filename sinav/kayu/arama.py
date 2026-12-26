import sys
from collections import defaultdict

sys.path.insert(0, "asistan")
from ara import asamalar, indeksi_yukle  # noqa: E402

PARCALAR, _ = indeksi_yukle()


def sayfa(parca):
    return f"{parca['dosya']}#{parca['sayfa']}"


def parcalar():
    metinler = defaultdict(list)
    for parca in PARCALAR:
        metinler[sayfa(parca)].append(parca["metin"])
    return {kimlik: "\n".join(metin) for kimlik, metin in metinler.items()}


def ara(soru, limit):
    sirali = asamalar(soru)["4. RERANKER"]
    return list(dict.fromkeys(sayfa(PARCALAR[no]) for no, _ in sirali))[:limit]
