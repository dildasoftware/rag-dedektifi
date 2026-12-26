import hashlib

from dodi import rag


def kimlik(dosya, metin):
    # ara() parçanın kimliğini döndürmüyor; dosya adı ve metnin özeti onu belirler.
    return f"{dosya}#{hashlib.md5(metin.encode()).hexdigest()[:10]}"


def parcalar():
    veri = rag._koleksiyon_al().get(include=["documents", "metadatas"])
    ciftler = zip(veri["documents"], veri["metadatas"], strict=True)
    return {kimlik(bilgi["dosya"], metin): metin for metin, bilgi in ciftler}


def ara(soru, limit):
    return [kimlik(s["dosya"], s["metin"]) for s in rag.ara(soru, k=limit)]
