"""Projenin sürüm notlarını ve sorularını bizim düzenimize çevirir."""

import json

from rag_dedektifi.dataset import write_dataset


def yaz(kaynak, hedef):
    def oku(ad):
        metin = (kaynak / "data" / "sample" / ad).read_text(encoding="utf-8")
        return [json.loads(satir) for satir in metin.split("\n") if satir.strip()]

    # Projenin geliştirme bölümü keşif, kilitli bölümü son ölçüm içindir.
    sorular = [
        (f"{bolum}-{n}", bolum, s)
        for bolum, ad in (("kesif", "eval_dev.jsonl"), ("test", "eval_test.jsonl"))
        for n, s in enumerate(oku(ad))
    ]
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {
                    "_id": f"{p['doc_id']}:{p['update_id']}",
                    "title": p["tool"] or "",
                    "text": f"{p['description']} (Versiyon: {p['version']})",
                }
                for p in oku("corpus.jsonl")
            ],
            "queries.jsonl": [
                {"_id": kimlik, "text": s["question"], "split": bolum, "status": "kontrol_edildi"}
                for kimlik, bolum, s in sorular
            ],
            "qrels/test.jsonl": [
                {"query-id": kimlik, "corpus-id": parca, "score": 1}
                for kimlik, _, s in sorular
                for parca in s["gold_passage_ids"]
            ],
        },
    )
