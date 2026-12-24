import json

from rag_dedektifi import wiki_eval
from rag_dedektifi.cli import main
from rag_dedektifi.dataset import load_dataset

FILES = {
    "corpus.jsonl": [
        {"_id": "10::0", "title": "Ay", "text": "Ay'ın\u2028yüzeyi", "url": "u"},
        {"_id": "11::4", "title": "Güneş", "text": "Güneş bir yıldızdır", "url": "u"},
    ],
    "queries.jsonl": [
        {"_id": "q001", "text": "Ay nedir?", "answer_span": "x", "source": "human"},
        {"_id": "q002", "text": "Ay'ın yüzeyi nasıl?", "answer_span": "x", "source": "llm-draft"},
        {"_id": "q003", "text": "Güneş nedir?", "answer_span": "x", "source": "human"},
    ],
    "qrels/test.jsonl": [
        {"query-id": "q001", "corpus-id": "10::0", "score": 1},
        {"query-id": "q002", "corpus-id": "10::0", "score": 1},
        {"query-id": "q003", "corpus-id": "11::4", "score": 1},
    ],
}


def fake_download(name):
    return "\n".join(json.dumps(row, ensure_ascii=False) for row in FILES[name]) + "\n"


def test_downloaded_files_become_a_valid_dataset(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(wiki_eval, "download", fake_download)
    assert main(["wiki", "--dataset", str(tmp_path)]) == 0
    assert "Geçerli: 2 parça, 3 soru" in capsys.readouterr().out
    dataset = load_dataset(tmp_path)
    assert dataset.corpus["10::0"].text == "Ay'ın\u2028yüzeyi"
    # Model taslağı, insan onaylı sayılmaz.
    assert dataset.queries["q001"].status == "onayli"
    assert dataset.queries["q002"].status == "kontrol_edildi"
    # Aynı makalenin soruları aynı bölümde kalır.
    assert dataset.queries["q001"].split == dataset.queries["q002"].split


def test_split_is_stable_and_roughly_one_third_test():
    splits = [wiki_eval.split_of(str(i)) for i in range(3000)]
    assert splits == [wiki_eval.split_of(str(i)) for i in range(3000)]
    assert 0.28 < splits.count("test") / 3000 < 0.39
