import json

import pytest

from rag_dedektifi.dataset import DatasetError, load_dataset

PASSAGES = [
    {"_id": "d#1", "title": "Yanık", "text": "Işıklı İĞNE, çözüm"},
    {"_id": "d#2", "title": "Yanık", "text": "İkinci"},
]
QUERIES = [{"_id": "s1", "text": "Yanık nasıl soğutulur?", "split": "kesif", "status": "taslak"}]
QRELS = [{"query-id": "s1", "corpus-id": "d#1", "score": 1}]


def write(folder, corpus=PASSAGES, queries=QUERIES, qrels=QRELS):
    (folder / "qrels").mkdir()
    for name, rows in (("corpus", corpus), ("queries", queries), ("qrels/test", qrels)):
        text = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)
        (folder / f"{name}.jsonl").write_text(text, encoding="utf-8")
    return folder


def test_turkish_text_and_multiple_relevant_passages(tmp_path):
    both = [*QRELS, {"query-id": "s1", "corpus-id": "d#2", "score": 1}]
    dataset = load_dataset(write(tmp_path, qrels=both))
    assert dataset.corpus["d#1"].text == "Işıklı İĞNE, çözüm"
    assert dataset.qrels["s1"] == {"d#1", "d#2"}


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"corpus": [*PASSAGES, PASSAGES[0]]}, "corpus.jsonl:3: yinelenen"),
        ({"corpus": [{**PASSAGES[0], "text": " "}]}, "corpus.jsonl:1: 'text' boş"),
        ({"queries": [*QUERIES, *QUERIES]}, "queries.jsonl:2: yinelenen"),
        ({"queries": [{**QUERIES[0], "split": "x"}]}, "queries.jsonl:1: split"),
        ({"queries": [{**QUERIES[0], "status": "x"}]}, "queries.jsonl:1: status"),
        ({"qrels": [{**QRELS[0], "corpus-id": "yok"}]}, "parça bulunamadı 'yok'"),
        ({"qrels": [{**QRELS[0], "query-id": "yok"}]}, "soru bulunamadı 'yok'"),
        ({"qrels": [{**QRELS[0], "score": 0}]}, "score 1 olmalı"),
        ({"qrels": [*QRELS, *QRELS]}, "test.jsonl:2: yinelenen"),
        ({"qrels": []}, "doğru parçası olmayan"),
    ],
)
def test_invalid_data_names_file_and_line(tmp_path, changes, message):
    with pytest.raises(DatasetError, match=message):
        load_dataset(write(tmp_path, **changes))


def test_unusual_line_separators_inside_text_do_not_split_a_row(tmp_path):
    text = "ilk\u2028ikinci\x85üçüncü"
    dataset = load_dataset(write(tmp_path, corpus=[{**PASSAGES[0], "text": text}]))
    assert dataset.corpus["d#1"].text == text


def test_invalid_json_and_missing_file(tmp_path):
    folder = write(tmp_path)
    (folder / "corpus.jsonl").write_text("{bozuk", encoding="utf-8")
    with pytest.raises(DatasetError, match="corpus.jsonl:1: geçersiz JSON"):
        load_dataset(folder)
    (folder / "corpus.jsonl").unlink()
    with pytest.raises(DatasetError, match="dosya bulunamadı"):
        load_dataset(folder)
