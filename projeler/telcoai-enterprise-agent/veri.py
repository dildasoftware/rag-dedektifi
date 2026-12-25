"""Projenin sık sorulan sorularını ve etiketli sorgularını bizim düzenimize çevirir."""

import json

from rag_dedektifi.dataset import write_dataset


def yaz(kaynak, hedef):
    def oku(*yol):
        return json.loads(kaynak.joinpath("data", *yol).read_text(encoding="utf-8"))

    # Projenin geliştirme bölümü keşif, ayırdığı bölüm son ölçüm içindir.
    sorular = [
        (bolum, s)
        for bolum, ad in (("kesif", "retrieval_eval"), ("test", "retrieval_holdout_v1"))
        for s in oku("evaluation", f"{ad}.json")["relevant_queries"]
    ]
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {
                    "_id": k["id"],
                    "title": k["question"],
                    "text": f"{' '.join(k['keywords'])} {k['answer']}",
                }
                for k in oku("knowledge_base.json")["entries"]
            ],
            "queries.jsonl": [
                {"_id": s["id"], "text": s["query"], "split": bolum, "status": "kontrol_edildi"}
                for bolum, s in sorular
            ],
            "qrels/test.jsonl": [
                {"query-id": s["id"], "corpus-id": kayit, "score": 1}
                for _, s in sorular
                for kayit in s["expected_entry_ids"]
            ],
        },
    )
