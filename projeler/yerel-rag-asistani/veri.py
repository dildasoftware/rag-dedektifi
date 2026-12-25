"""Projenin notlarını ve cevaplı sorularını bizim düzenimize çevirir. Parça = belge."""

import json

from rag_dedektifi.dataset import write_dataset


def yaz(kaynak, hedef):
    dosya = kaynak / "tests" / "eval_questions.json"
    hepsi = json.loads(dosya.read_text(encoding="utf-8-sig"))
    sorular = {f"q{n}": s for n, s in enumerate(hepsi) if s["type"] == "answerable"}
    belgeler = kaynak / "data" / "docs"
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {
                    "_id": yol.relative_to(belgeler).as_posix(),
                    "title": yol.stem,
                    "text": yol.read_text(encoding="utf-8"),
                }
                for yol in sorted(belgeler.rglob("*.md"))
            ],
            # Projede bölüm yok: her üçüncü soru son ölçüme ayrılır.
            "queries.jsonl": [
                {
                    "_id": kimlik,
                    "text": s["question"],
                    "split": "test" if int(kimlik[1:]) % 3 == 0 else "kesif",
                    "status": "kontrol_edildi",
                }
                for kimlik, s in sorular.items()
            ],
            "qrels/test.jsonl": [
                {"query-id": kimlik, "corpus-id": belge, "score": 1}
                for kimlik, s in sorular.items()
                for belge in s["expected_sources"]
            ],
        },
    )
