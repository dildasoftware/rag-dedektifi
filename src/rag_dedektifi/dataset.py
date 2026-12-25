"""BEIR düzenindeki veri setini okur ve doğrular.

corpus.jsonl      {"_id", "title", "text"}
queries.jsonl     {"_id", "text", "split", "status"}
qrels/test.jsonl  {"query-id", "corpus-id", "score"}
"""

import json
from dataclasses import dataclass
from pathlib import Path

SPLITS = ("kesif", "test")
STATUSES = ("taslak", "kontrol_edildi", "onayli", "reddedildi")


class DatasetError(ValueError):
    """Veri setinde, dosya adı ve satır numarasıyla bildirilen hata."""


@dataclass(frozen=True)
class Passage:
    id: str
    title: str
    text: str


@dataclass(frozen=True)
class Query:
    id: str
    text: str
    split: str
    status: str


@dataclass(frozen=True)
class Dataset:
    corpus: dict[str, Passage]
    queries: dict[str, Query]
    qrels: dict[str, frozenset[str]]


def _rows(path: Path, fields: tuple[str, ...]):
    """Her dolu satırı (konum, kayıt) olarak verir; metin alanları boş olamaz."""
    if not path.exists():
        raise DatasetError(f"{path}: dosya bulunamadı")
    # splitlines() değil: o, metnin içindeki U+2028 gibi karakterlerde de satırı böler.
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not line.strip():
            continue
        where = f"{path.name}:{number}"
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise DatasetError(f"{where}: geçersiz JSON ({error.msg})") from error
        if not isinstance(row, dict):
            raise DatasetError(f"{where}: her satır bir JSON nesnesi olmalı")
        for field in fields:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                raise DatasetError(f"{where}: '{field}' boş veya eksik")
        yield where, row


def load_dataset(folder: Path) -> Dataset:
    corpus: dict[str, Passage] = {}
    for where, row in _rows(folder / "corpus.jsonl", ("_id", "title", "text")):
        if row["_id"] in corpus:
            raise DatasetError(f"{where}: yinelenen parça kimliği '{row['_id']}'")
        corpus[row["_id"]] = Passage(row["_id"], row["title"], row["text"])

    queries: dict[str, Query] = {}
    for where, row in _rows(folder / "queries.jsonl", ("_id", "text", "split", "status")):
        if row["_id"] in queries:
            raise DatasetError(f"{where}: yinelenen soru kimliği '{row['_id']}'")
        if row["split"] not in SPLITS:
            raise DatasetError(f"{where}: split {SPLITS} içinden olmalı")
        if row["status"] not in STATUSES:
            raise DatasetError(f"{where}: status {STATUSES} içinden olmalı")
        queries[row["_id"]] = Query(row["_id"], row["text"], row["split"], row["status"])

    relevant: dict[str, set[str]] = {}
    for where, row in _rows(folder / "qrels" / "test.jsonl", ("query-id", "corpus-id")):
        query_id, passage_id = row["query-id"], row["corpus-id"]
        if query_id not in queries:
            raise DatasetError(f"{where}: soru bulunamadı '{query_id}'")
        if passage_id not in corpus:
            raise DatasetError(f"{where}: parça bulunamadı '{passage_id}'")
        if type(row.get("score")) is not int or row["score"] != 1:
            raise DatasetError(f"{where}: score 1 olmalı")
        if passage_id in relevant.setdefault(query_id, set()):
            raise DatasetError(f"{where}: yinelenen eşleşme '{query_id}' / '{passage_id}'")
        relevant[query_id].add(passage_id)

    if missing := sorted(queries.keys() - relevant.keys()):
        raise DatasetError(f"qrels/test.jsonl: doğru parçası olmayan sorular: {missing}")
    return Dataset(corpus, queries, {q: frozenset(ids) for q, ids in relevant.items()})


def write_dataset(folder: Path, files: dict[str, list[dict]]) -> None:
    """Satırları yazar; anahtarlar klasör içindeki dosya yollarıdır."""
    for name, rows in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(row, ensure_ascii=False) for row in rows]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
