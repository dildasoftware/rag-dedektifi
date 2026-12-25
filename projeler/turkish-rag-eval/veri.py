"""Projenin makalelerini ve elle yazılmış sorularını bizim düzenimize çevirir. Parça = makale."""

import json

from rag_dedektifi.dataset import write_dataset


def _elle_mi(soru):
    """Projenin kendi kuralı (gold.py): model taslakları ve tartışmalı sorular dışarıda."""
    karar = (soru.get("human_review") or {}).get("verdict")
    tartismali = soru.get("review") == "needs-human" and karar not in ("ok", "fixed")
    return karar != "rejected" and not tartismali and soru.get("source") != "llm-draft"


def yaz(kaynak, hedef):
    def oku(yol):
        return json.loads(yol.read_text(encoding="utf-8"))

    makaleler = oku(kaynak / "data" / "raw" / "corpus.json")
    klasor = kaynak / "data" / "eval"
    dosyalar = [klasor / "gold.json", *sorted((klasor / "contrib").glob("*.json"))]
    sorular = [s for dosya in dosyalar for s in oku(dosya) if _elle_mi(s)]
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {"_id": m["doc_id"], "title": m["title"], "text": m["text"]} for m in makaleler
            ],
            # Projede bölüm yok: her üçüncü soru son ölçüme ayrılır.
            "queries.jsonl": [
                {
                    "_id": s["qid"],
                    "text": s["question"],
                    "split": "test" if n % 3 == 0 else "kesif",
                    "status": "kontrol_edildi",
                }
                for n, s in enumerate(sorular)
            ],
            "qrels/test.jsonl": [
                {"query-id": s["qid"], "corpus-id": s["doc_id"], "score": 1} for s in sorular
            ],
        },
    )
