# Projenin kodu import edilince model indirip belge işliyor (ingest.py) ya da yerel yapay zekâ
# programı istiyor (api.py). Bu yüzden iki işlevi aynen aktarıldı; ayarlar değişmedi.
from functools import cache
from pathlib import Path

MODEL = "efeturkol/bddk-embedding-model"


def bol(text, max_chunk_size=600):  # ingest.py: split_into_chunks
    if "\n\n" in text:
        paragraphs = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 30]
    else:
        paragraphs = [p.strip() for p in text.split("\n") if len(p.strip()) > 30]
    chunks = []
    current_chunk = ""
    for paragraph in paragraphs:
        if len(current_chunk) + len(paragraph) > max_chunk_size and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = paragraph
        else:
            current_chunk += "\n" + paragraph if current_chunk else paragraph
    if current_chunk:
        chunks.append(current_chunk.strip())
    return chunks


@cache
def parcalar():
    import pdfplumber

    hepsi = {}
    for dosya in sorted(Path("belgeler").glob("*.pdf")):
        with pdfplumber.open(dosya) as pdf:
            sayfalar = [sayfa.extract_text() for sayfa in pdf.pages]
        metin = "".join(sayfa + "\n" for sayfa in sayfalar if sayfa)
        for sira, parca in enumerate(bol(metin), 1):
            hepsi[f"{dosya.stem}#{sira}"] = parca
    return hepsi


@cache
def model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL)


@cache
def vektorler():
    return model().encode(list(parcalar().values()), normalize_embeddings=True)


def ara(soru, limit):
    # Projedeki kosinüs hesabı; vektörler önceden bir uzunluğa getirildiği için çarpım yetiyor.
    puanlar = vektorler() @ model().encode(soru, normalize_embeddings=True)
    adlar = list(parcalar())
    return [(adlar[i], float(puanlar[i])) for i in (-puanlar).argsort()[:limit]]
