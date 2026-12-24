"""İkinci veri seti: Türkçe Vikipedi parçaları ve 296 soru (mteb/turkish-rag-eval).

Metinler CC BY-SA 4.0 lisanslıdır ve bu depoda tutulmaz; sabit bir sürümden indirilir.
"""

import hashlib
import json
import urllib.request
from pathlib import Path

SOURCE_URL = "https://huggingface.co/datasets/mteb/turkish-rag-eval"
SOURCE_COMMIT = "1666040a6b9b383e358b0ec34ec40958c619b507"

# Kaynak setteki etiketlerin bizdeki karşılığı: insan sorularını hazırlayan kişi kendisi
# eşleştirdi; model taslakları iki kez etiketlendi ama insan tarafından doğrulanmadı.
_STATUS = {"human": "onayli", "llm-draft": "kontrol_edildi"}


def split_of(article_id: str) -> str:
    """Bölüm makaleye göre seçilir: aynı makalenin soruları iki bölüme dağılmaz."""
    digest = hashlib.sha256(article_id.encode()).digest()
    return "test" if digest[0] % 3 == 0 else "kesif"


def _rows(text: str) -> list[dict]:
    return [json.loads(line) for line in text.split("\n") if line.strip()]


def convert(corpus: str, queries: str, qrels: str) -> dict[str, list[dict]]:
    """Kaynak dosyaların içeriğini bizim alanlarımıza çevirir; anahtarlar dosya yollarıdır."""
    relevant = _rows(qrels)
    article = {row["query-id"]: row["corpus-id"].split("::")[0] for row in relevant}
    return {
        "corpus.jsonl": [
            {"_id": row["_id"], "title": row["title"], "text": row["text"], "url": row["url"]}
            for row in _rows(corpus)
        ],
        "queries.jsonl": [
            {
                "_id": row["_id"],
                "text": row["text"],
                "split": split_of(article[row["_id"]]),
                "status": _STATUS[row["source"]],
            }
            for row in _rows(queries)
        ],
        "qrels/test.jsonl": relevant,
    }


def download(name: str) -> str:
    url = f"{SOURCE_URL}/resolve/{SOURCE_COMMIT}/full/passages/{name}"
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read().decode("utf-8")


def write_wiki_dataset(folder: Path) -> None:
    files = convert(*(download(n) for n in ("corpus.jsonl", "queries.jsonl", "qrels/test.jsonl")))
    for name, rows in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(row, ensure_ascii=False) for row in rows]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
