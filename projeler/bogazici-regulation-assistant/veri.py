"""Projenin yönetmelik parçalarını ve cevaplı sorularını bizim düzenimize çevirir."""

import json

from rag_dedektifi.dataset import write_dataset


def _dogru_mu(parca, kaynaklar):
    """Projenin kendi kuralı (evaluation/evaluate.py, is_relevant): belge ve madde eşleşmeli."""
    return any(
        parca["doc_id"] == k["doc_id"] and (not k["madde"] or str(parca["madde_no"]) in k["madde"])
        for k in kaynaklar
    )


def yaz(kaynak, hedef):
    dosya = kaynak / "data" / "processed" / "chunks.jsonl"
    parcalar = [json.loads(s) for s in dosya.read_text(encoding="utf-8").split("\n") if s.strip()]
    altin = json.loads((kaynak / "evaluation" / "gold_set.json").read_text(encoding="utf-8"))
    sorular = [s for s in altin["items"] if not s["expect_no_answer"]]
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {
                    "_id": p["chunk_id"],
                    "title": f"{p['regulation']} {p['madde_title']}".strip(),
                    "text": p["text"],
                }
                for p in parcalar
            ],
            # Projede bölüm yok: her üçüncü soru son ölçüme ayrılır.
            "queries.jsonl": [
                {
                    "_id": f"q{s['id']}",
                    "text": s["question"],
                    "split": "test" if s["id"] % 3 == 0 else "kesif",
                    "status": "kontrol_edildi",
                }
                for s in sorular
            ],
            "qrels/test.jsonl": [
                {"query-id": f"q{s['id']}", "corpus-id": p["chunk_id"], "score": 1}
                for s in sorular
                for p in parcalar
                if _dogru_mu(p, s["gold_sources"])
            ],
        },
    )
