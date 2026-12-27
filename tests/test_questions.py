import csv
import re

import pytest

from rag_dedektifi.cli import main
from rag_dedektifi.local import _read_rows, copy_example, read_table
from rag_dedektifi.questions import (
    GUIDE_TEXT,
    STYLES,
    collect,
    problems,
    style_of,
    write_draft,
)

LOAN = (
    "Ödünç alınan kitaplar on beş gün içinde iade edilmelidir. Geciken her gün 2 TL ücret alınır."
)
SEARCH = """import json
from pathlib import Path


def parcalar():
    return json.loads(Path("parcalar.json").read_text(encoding="utf-8"))


def ara(soru, limit):
    return list(parcalar())[:limit]
"""
PASSAGES = {
    f"p{i}": f"{LOAN} Bu kural {i} numaralı salon için geçerlidir ve yıl boyunca uygulanır."
    for i in range(30)
}
QUESTIONS = {
    "terim": "Kitabı kaç gün içinde teslim etmem gerekiyor?",
    "gunluk": "Aldığım romanı en geç ne zaman getireyim, gün sınırı var mı?",
}


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "dedektif"
    folder.mkdir()
    (folder / "sorular.csv").write_text("soru,dogru\n", encoding="utf-8")
    return tmp_path


def fill(project, answer):
    """Taslağın her satırını `answer(satır)` ile doldurur."""
    path = project / "dedektif" / "taslak.csv"
    rows = [row for _, row in read_table(path, ("parca",))[0]]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(row | answer(row) for row in rows)
    return rows


def test_draft_is_random_repeatable_and_empty(project):
    assert write_draft(project, PASSAGES | {"kısa": "Üç kelime var."}, 10, seed=1) == 10
    path = project / "dedektif" / "taslak.csv"
    first = path.read_bytes()
    rows = [row for _, row in read_table(path, ("parca", "soru"))[0]]
    assert [r["parca"] for r in rows] != sorted(PASSAGES)[:10]
    assert "kısa" not in {r["parca"] for r in rows}
    assert not any(r["soru"] or r["kanit"] for r in rows)
    assert all(r["uslup"] == style_of(r["parca"]) for r in rows)
    write_draft(project, PASSAGES | {"kısa": "Üç kelime var."}, 10, seed=1)
    assert path.read_bytes() == first


def test_short_passages_only_fill_the_gap(project):
    short = {f"k{i}": "Kütüphane her gün saat dokuzda açılır." for i in range(5)}
    assert write_draft(project, short | PASSAGES, 32, seed=1) == 32
    rows = read_table(project / "dedektif" / "taslak.csv", ("parca",))[0]
    assert [row["parca"][0] for _, row in rows] == ["p"] * 30 + ["k"] * 2


def test_example_in_the_guide_follows_the_rules():
    rows = re.findall(r"^\| (terim|gunluk) \| (.+?) \| (.+?) \|$", GUIDE_TEXT, re.MULTILINE)
    assert {style for style, *_ in rows} == set(STYLES)
    text = re.search(r'metin: "(.+?)"', GUIDE_TEXT)[1]
    for style, question, evidence in rows:
        assert problems(question, evidence, text, STYLES[style]) == []


def test_good_questions_are_added_once_and_bad_ones_explained(project):
    write_draft(project, PASSAGES, 6, seed=1)
    seen = set()

    def answer(row):
        if row["uslup"] in seen:
            return {}
        seen.add(row["uslup"])
        return {"soru": QUESTIONS[row["uslup"]], "kanit": "on beş gün içinde"}

    fill(project, answer)
    review = collect(project, PASSAGES)
    assert len(review.accepted) == len(seen) and review.empty == 6 - len(seen)
    again = collect(project, PASSAGES)
    assert not again.accepted and again.total == len(seen)

    fill(project, lambda row: {"soru": "Ödünç alınan kitaplar ne olur?", "kanit": "yirmi gün"})
    reasons = " ".join(collect(project, PASSAGES).rejected[0][2])
    assert "kanıt parçada yok" in reasons and "fazla kolay" in reasons


def test_existing_file_keeps_its_format(project):
    path = project / "dedektif" / "sorular.csv"
    path.write_bytes("not;soru;dogru\nönemli;Eski soru mu?;p1".encode("cp1254"))
    write_draft(project, PASSAGES, 1, seed=1)
    fill(project, lambda row: {"soru": QUESTIONS[row["uslup"]], "kanit": "on beş gün"})
    collect(project, PASSAGES)
    text = path.read_bytes().decode("cp1254")
    assert text.startswith("not;soru;dogru\nönemli;Eski soru mu?;p1\n;")
    assert len(_read_rows(path)) == 2


def test_unknown_passage_is_explained(project):
    write_draft(project, PASSAGES, 1, seed=1)
    fill(project, lambda row: {"parca": "03.Oca", "soru": "Nedir?", "kanit": "x"})
    assert "Excel" in collect(project, PASSAGES).rejected[0][2][0]


def test_command_walks_through_both_steps(project, capsys):
    import json

    (project / "dedektif" / "arama.py").write_text(SEARCH, encoding="utf-8")
    (project / "parcalar.json").write_text(json.dumps(PASSAGES), encoding="utf-8")
    assert main(["questions", str(project), "--count", "5"]) == 0
    assert "5 parça seçildi" in capsys.readouterr().out
    fill(project, lambda row: {"soru": QUESTIONS[row["uslup"]], "kanit": "on beş gün içinde"})
    assert main(["questions", str(project)]) == 0
    out = capsys.readouterr().out
    assert "soru eklendi" in out and "en az 35" in out and "cevap: on beş gün içinde" in out


def test_empty_questions_point_to_the_command(tmp_path, capsys):
    copy_example(tmp_path / "p")
    (tmp_path / "p" / "dedektif" / "sorular.csv").write_text("soru,dogru\n", encoding="utf-8")
    assert main(["check", str(tmp_path / "p")]) == 1
    assert "rag-dedektifi questions" in capsys.readouterr().err


def test_report_separates_repairing_from_other_gains():
    from rag_dedektifi.lab import Finding, FixEffect, Verdict
    from rag_dedektifi.report import verdict_text

    finding = Finding(("bosluk_eksik",), ("yazim_duzeltme",))
    # Gerçek bir denemeden: bozuk soruların hiçbiri düzelmedi, kazanç düzgün yazımdandı.
    other = Verdict(34, 6.0, {}, FixEffect(0.0, 1.0, 5.0, 2.0))
    assert other.fix_works and not other.fix_repairs
    assert "BU YAZIMI ONARMIYOR" in verdict_text(finding, other)
    real = Verdict(34, 12.0, {}, FixEffect(10.0, 0.0, 5.0, 2.0))
    assert real.fix_repairs and "düzeltme işe yarıyor" in verdict_text(finding, real)
