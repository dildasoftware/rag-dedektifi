"""Projenin mevzuat maddelerini ve cevaplı sorularını bizim düzenimize çevirir."""

import json

from rag_dedektifi.dataset import write_dataset

BOLUM = {"dev": "kesif", "holdout": "test"}


def _satirlar(yol):
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").split("\n") if s.strip()]


def yaz(kaynak, hedef):
    metin = {s["qid"]: s["question"] for s in _satirlar(kaynak / "eval" / "questions.jsonl")}
    # Kategori A: cevabı belgelerde bulunan sorular. Proje de aramayı yalnızca bunlarla ölçer.
    sorular = [s for s in _satirlar(kaynak / "eval" / "labels.jsonl") if s["category"] == "A"]
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {
                    "_id": m["id"],
                    "title": f"{m['doc_label']} {m['title']}".strip(),
                    "text": m["text"],
                }
                for m in _satirlar(kaynak / "data" / "corpus.jsonl")
            ],
            # Etiketleri biz onaylamadık; sonuçlar bu yüzden "geçici" görünür.
            "queries.jsonl": [
                {
                    "_id": s["qid"],
                    "text": metin[s["qid"]],
                    "split": BOLUM[s["split"]],
                    "status": "kontrol_edildi",
                }
                for s in sorular
            ],
            "qrels/test.jsonl": [
                {"query-id": s["qid"], "corpus-id": madde, "score": 1}
                for s in sorular
                for madde in s["gold"]
            ],
        },
    )
