import subprocess
import sys

import pytest

from rag_dedektifi.cli import main
from rag_dedektifi.dataset import Passage, Query
from rag_dedektifi.fixes import QUERY_FIXES, TARGETED_FIXES, with_query_fixes
from rag_dedektifi.lab import Finding, FixEffect, Verdict
from rag_dedektifi.ready_code import proven, save_code, together, write_code
from rag_dedektifi.variations import ALL_COMPONENTS, combine

TEXTS = [
    "Yanık olan yere ne yapılır? Yanık soğuk su altında tutulur, saat başı bakılır.",
    "Herkes hangi şehirde olduğunu bir kaza anında söylemeli. III. bölüm İSTANBUL'da IŞIK",
    "Birçok kişi başvurusu için başvurabilir. Başvuru ücretsizdir, kayıt ücreti yoktur.",
]
QUESTIONS = ["Yanık soğuk suda ne kadar tutulur?", "Herkes hangi şehirde başvurabilir?"]
ALL = tuple(QUERY_FIXES | TARGETED_FIXES)


def measured(fixes, text):
    seen = []
    engine = type("Spy", (), {"search": lambda self, query, limit=10: seen.append(query) or []})()
    corpus = {str(i): Passage(str(i), "", t) for i, t in enumerate(TEXTS)}
    with_query_fixes(corpus, engine, fixes).search(text)
    return seen[0]


@pytest.mark.parametrize("fixes", [*((name,) for name in ALL), ("yazim_duzeltme", *ALL[2:]), ALL])
def test_written_code_does_exactly_what_was_measured(fixes, tmp_path):
    # Dosya, aracın kurulu olmadığı bir Python'da çalışmalı: -I ve -S paketleri kapatır.
    path = save_code(tmp_path, fixes)
    asked = [
        combine(Query(f"q{i}", text, "kesif", "onayli"), (name,), set(), seed)
        for i, text in enumerate(QUESTIONS)
        for name in ALL_COMPONENTS
        for seed in range(4)
    ]
    runner = tmp_path / "calistir.py"
    runner.write_text(
        f"import sys\nsys.path.insert(0, {str(tmp_path)!r})\n"
        f"from {path.stem} import Duzeltici\n"
        f"d = Duzeltici({TEXTS!r})\n"
        f"sys.stdout.buffer.write('\\n'.join(map(d, {asked!r})).encode('utf-8'))\n",
        encoding="utf-8",
    )
    run = subprocess.run([sys.executable, "-I", "-S", str(runner)], capture_output=True)
    assert run.returncode == 0, run.stderr.decode("utf-8", "replace")
    assert run.stdout.decode("utf-8").split("\n") == [measured(fixes, text) for text in asked]


def test_only_needed_steps_are_written():
    code = write_code(("kucuk_harfe_cevir",))
    assert "class SpellingRepair" not in code and "lower_tr," in code
    assert "rag_dedektifi." not in code


def test_existing_file_is_never_overwritten(tmp_path):
    first = save_code(tmp_path, ("yazim_duzeltme",))
    before = first.read_text(encoding="utf-8")
    second = save_code(tmp_path, ("uzayan_kisaltma",))
    assert second.name == "duzeltme_yeni.py" and first.read_text(encoding="utf-8") == before


def verdict(recovered, loss=10.0, total=50):
    return Verdict(total, loss, {}, FixEffect(recovered, 0, 0, 0))


def test_only_fixes_that_repair_their_own_error_are_offered():
    good, bad = (
        Finding(("ascii",), ("yazim_duzeltme",)),
        Finding(("ascii",), ("kucuk_harfe_cevir",)),
    )
    only_clean = Verdict(50, 10.0, {}, FixEffect(0, 0, 9, 0))
    assert proven([good, bad], [verdict(9), verdict(0)]) == {"yazim_duzeltme": [good]}
    assert proven([good], [only_clean]) == {}


def test_combination_that_stops_working_falls_back_to_one_fix():
    class FakeLab:
        allowed_fixes = ("yazim_duzeltme", "bitisik_ayirma")

        def verify(self, finding, seeds):
            return verdict(0 if len(finding.fixes) > 1 else 8)

    works = {
        "yazim_duzeltme": [Finding((c,), ("yazim_duzeltme",)) for c in ("ascii", "kismi_ascii")],
        "bitisik_ayirma": [Finding(("bosluk_eksik",), ("bitisik_ayirma",))],
    }
    fixes, results = together(FakeLab(), works)
    assert fixes == ("yazim_duzeltme",) and len(results) == 2


def test_demo_report_comes_with_ready_code(tmp_path):
    folder = tmp_path / "p"
    assert main(["demo", str(folder)]) == 0
    report = (folder / "dedektif/rapor.md").read_text(encoding="utf-8")
    assert "## Hazır kod" in report and "from duzeltme import Duzeltici" in report
    compile((folder / "dedektif/duzeltme.py").read_text(encoding="utf-8"), "duzeltme.py", "exec")
