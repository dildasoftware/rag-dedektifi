import importlib.util
import json
import random
from pathlib import Path

import pytest

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.cli import main
from rag_dedektifi.dataset import write_dataset
from rag_dedektifi.exam import measure
from rag_dedektifi.experience import Experience, save
from rag_dedektifi.fixes import QUERY_FIXES, with_query_fixes
from rag_dedektifi.lab import Finding, Lab
from rag_dedektifi.text import tokens_plain
from rag_dedektifi.variations import COMPONENTS

SCRIPT = Path(__file__).parents[1] / "betikler" / "son_sinav.py"
_spec = importlib.util.spec_from_file_location("son_sinav", SCRIPT)
son_sinav = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(son_sinav)


def test_only_the_held_out_questions_are_measured(dataset):
    asked = []

    class Spy(BM25):
        def search(self, query, limit=10):
            asked.append(query)
            return super().search(query, limit)

    engine = Spy(dataset.corpus, tokens_plain)

    def build(fixes):
        return with_query_fixes(dataset.corpus, engine, fixes)

    lab = Lab(dataset, build, "test", seed=0, fixes=QUERY_FIXES)
    findings = [
        Finding(("ascii",)),
        Finding(("ascii", "gundelik")),  # iki bozulmalı: 1. ölçüye girmez
        Finding(("ascii",), ("yazim_duzeltme",)),
    ]
    result = measure(lab, {601: findings})
    # "yanik bolgeyi sogutun": tek test sorusu harfsiz yazılınca kaybolur, düzeltme geri getirir.
    assert (result["soru"], result["bulunan"]) == (1, 1)
    assert set(result["kayip"]) == set(COMPONENTS)
    assert result["kayip"]["ascii"] == 1.0 and result["kayip"]["noktalamasiz"] == 0.0
    run = result["kosular"][0]
    assert run["acik"] == ["ascii"]
    assert [(f["duzeltme"], f["net"]) for f in run["duzeltme"]] == [(("yazim_duzeltme",), 1.0)]
    assert not any("kana" in query.lower() for query in asked)  # kesif sorusu sorulmadı


@pytest.fixture
def folder(tmp_path):
    """Sekiz uydurma proje; `ascii` bildiriliyor, iki blokta beşer seed."""

    def write(ascii_loss, net=0.2, projects=8):
        for n in range(projects):
            losses = dict.fromkeys(COMPONENTS, 0.05) | {"ascii": ascii_loss(n)}
            for first in (601, 606):
                runs = [
                    {"seed": s, "acik": ["ascii"], "duzeltme": [{"net": net}]}
                    for s in range(first, first + 5)
                ]
                row = {"veri_seti": f"p{n}", "arama": "bm25", "bolum": "test", "soru": 9}
                row |= {"bulunan": 9, "kayip": losses, "kosular": runs}
                (tmp_path / f"sinav-p{n}-{first}.json").write_text(json.dumps(row), "utf-8")
        return tmp_path

    return write


def test_real_weaknesses_pass(folder, capsys):
    son_sinav.main(folder(lambda n: 0.25 + n / 100), 8)
    out = capsys.readouterr().out
    assert out.count("KARAR: yeni sorularda da geçerli") == 2
    assert "p = 0.0078" in out and "+23.5 puan" in out  # ortalama (20..27) puan


def test_noise_and_harmful_fixes_do_not_pass(folder, capsys):
    son_sinav.main(folder(lambda n: 0.05 + (-1) ** n * (n + 1) / 100, net=-0.1), 8)
    assert capsys.readouterr().out.count("KARAR: kanıtlanmadı") == 2


def test_incomplete_exam_shows_no_result(folder, capsys):
    path = folder(lambda n: 0.3)
    with pytest.raises(SystemExit, match="eksik ölçüm"):
        son_sinav.main(path, 9)
    (path / "sinav-p0-606.json").unlink()
    with pytest.raises(SystemExit, match="eksik ölçüm"):
        son_sinav.main(path, 8)
    assert capsys.readouterr().out == ""


def test_searches_of_one_project_count_once():
    losses = dict.fromkeys(COMPONENTS, 0.0) | {"ascii": 0.4}
    run = {"kayip": losses, "acik": ["ascii"], "duzeltme": []}
    silent = {"kayip": losses, "acik": [], "duzeltme": []}
    other = run | {"acik": ["buyuk_harf"]}
    rows = {("a", "x"): [run], ("a", "y"): [other] * 9, ("b", "x"): [silent]}
    weaknesses, fixes = son_sinav.proje_degerleri(rows)
    assert weaknesses == {"a": pytest.approx((0.4 - 0.04) / 2)}  # bulgusu olmayan b girmez
    assert fixes == {}


def test_holm():
    assert son_sinav.holm({"a": 0.02, "b": 0.04}) == {"a": True, "b": True}
    assert son_sinav.holm({"a": 0.03, "b": 0.04}) == {"a": False, "b": False}


def test_exam_command_from_start_to_finish(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    rng = random.Random(1)
    words = ["çığlık", "şöğüt", "ırmağı", "güğüm", "ölçüğü", "dağcığı", "üşüdü", "bağcığı"]
    corpus = [
        {"_id": f"d{n}", "title": "Konu", "text": f"{rng.choice(words)}{n} {words[n % 8]}ş{n}ğ"}
        for n in range(40)
    ]
    write_dataset(
        tmp_path / "uydurma",
        {
            "corpus.jsonl": corpus,
            "queries.jsonl": [
                {
                    "_id": f"s{n}",
                    "text": corpus[n]["text"],
                    "split": "test" if n % 3 == 0 else "kesif",
                    "status": "onayli",
                }
                for n in range(40)
            ],
            "qrels/test.jsonl": [
                {"query-id": f"s{n}", "corpus-id": f"d{n}", "score": 1} for n in range(40)
            ],
        },
    )
    command = ["exam", "--dataset", "uydurma", "--analyzer", "basit", "--split", "test"]
    assert main(command) == 1
    assert "deneyim hafızası gerekli" in capsys.readouterr().err
    losses = dict.fromkeys(COMPONENTS, 0.0) | {"ascii": 0.5}
    save(Experience("baska", "bm25", "kelime", 30, losses, {}), tmp_path / "deneyim")
    assert main([*command, "--memory", "deneyim", "--seed", "601"]) == 0
    assert "kayıp" not in capsys.readouterr().out  # sonuç ekrana yazılmaz
    result = json.loads(next((tmp_path / "results").glob("sinav-*.json")).read_text("utf-8"))
    assert result["bolum"] == "test" and result["yontem"] == "ucb-hafiza"
    assert result["soru"] == 14 and [r["seed"] for r in result["kosular"]] == [*range(601, 606)]
