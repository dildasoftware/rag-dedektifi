import shutil
from pathlib import Path

import pytest

from rag_dedektifi.cli import main
from rag_dedektifi.first_aid import split_steps

REPO_DATA = Path(__file__).parents[1] / "data" / "ilk-yardim"
DOCUMENT = "# Yanık\n\n1. Suya tutun.\n2. Şu ikisi:\n   - örtün\n\nKaynak: Bakanlık\n(2011)\n"


def test_split_steps_drops_the_attribution():
    assert split_steps(DOCUMENT) == ("Yanık", [(1, "Suya tutun."), (2, "Şu ikisi: - örtün")])


def test_corpus_then_validate_and_review(tmp_path, capsys):
    documents = tmp_path / "kaynak" / "data" / "documents" / "tibbi"
    documents.mkdir(parents=True)
    (documents / "05_yanik.md").write_text(DOCUMENT, encoding="utf-8")
    dataset = tmp_path / "veri"
    (dataset / "qrels").mkdir(parents=True)
    (dataset / "queries.jsonl").write_text(
        '{"_id":"s1","text":"Yanık?","split":"test","status":"onayli"}', encoding="utf-8"
    )
    (dataset / "qrels" / "test.jsonl").write_text(
        '{"query-id":"s1","corpus-id":"05_yanik#1","score":1}', encoding="utf-8"
    )
    review = tmp_path / "onay.md"
    location = ["--dataset", str(dataset)]
    assert main(["corpus", "--source", str(tmp_path / "kaynak"), *location]) == 0
    assert main(["validate", *location]) == 0
    assert "2 parça, 1 soru" in capsys.readouterr().out
    assert main(["review", "--output", str(review), *location]) == 0
    assert "Suya tutun." in review.read_text(encoding="utf-8")


def test_validate_reports_errors(tmp_path, capsys):
    shutil.copy(REPO_DATA / "queries.jsonl", tmp_path)
    assert main(["validate", "--dataset", str(tmp_path)]) == 1
    assert "corpus.jsonl: dosya bulunamadı" in capsys.readouterr().err


def test_help_lists_only_what_users_need(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    out = capsys.readouterr().out
    assert all(name in out for name in ("init", "check", "inspect", "questions", "diff", "demo"))
    assert "baseline" not in out and "==SUPPRESS==" not in out
