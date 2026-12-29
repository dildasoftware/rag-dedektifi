import math
import sys
from pathlib import Path

import pytest

from rag_dedektifi import local
from rag_dedektifi.cli import main
from rag_dedektifi.lab import Finding, FixEffect, Verdict
from rag_dedektifi.local import LocalError, build_dataset, find_python
from rag_dedektifi.metrics import wilson_interval
from rag_dedektifi.plain_report import (
    nothing_found,
    plain_report,
    questions_needed,
    user_findings,
)

# Projenin kendi modülü `arama` adını taşıyor: dedektif/arama.py onu gölgelememeli.
MODULE = """
from dataclasses import dataclass

@dataclass
class Parca:
    kimlik: int
    metin: str

KELIMELER = "çığlık söğüt ırmak güğüm ölçü dağcı üşüme bağcı şarkı öğüt ışık çözüm".split()
PARCALAR = [Parca(n, f"{k} {'ğışçö'[n % 5]}{k}") for n, k in enumerate(KELIMELER * 3)]
PARCALAR = [Parca(p.kimlik, f"{p.metin} konu{p.kimlik}") for p in PARCALAR]

def bul(soru):
    print("proje ekrana yazıyor")
    kelimeler = set(soru.split())
    puan = {p.kimlik: len(kelimeler & set(p.metin.split())) for p in PARCALAR}
    return [k for k in sorted(puan, key=lambda k: -puan[k]) if puan[k]]
"""
BRIDGE = """
from arama import PARCALAR, bul

def parcalar():
    return {p.kimlik: p.metin for p in PARCALAR}

def ara(soru, limit):
    return bul(soru)[:limit]
"""


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "projem"
    folder.mkdir()
    (folder / "arama.py").write_text(MODULE, encoding="utf-8")
    assert main(["init", str(folder)]) == 0
    return folder


def fill(folder, questions, bridge=BRIDGE):
    (folder / "dedektif" / "arama.py").write_text(bridge, encoding="utf-8")
    (folder / "dedektif" / "sorular.csv").write_text(questions, encoding="utf-8")


def run(command, folder, *extra):
    return main([command, str(folder), "--python", sys.executable, *extra])


def questions(count=24):
    words = "çığlık söğüt ırmak güğüm ölçü dağcı üşüme bağcı şarkı öğüt ışık çözüm".split()
    rows = [f"{words[n % 12]} {'ğışçö'[n % 5]}{words[n % 12]},{n}" for n in range(count)]
    return "\n".join(["soru,dogru", *rows])


def test_init_never_overwrites(project, capsys):
    fill(project, "soru,dogru\nbenim sorum,1")
    assert main(["init", str(project)]) == 0
    assert "benim sorum" in (project / "dedektif" / "sorular.csv").read_text("utf-8")
    assert main(["init", str(project / "yok")]) == 1
    assert "diye bir klasör yok" in capsys.readouterr().err


def test_templates_say_what_to_fill(project, capsys):
    assert run("check", project) == 1
    assert "parcalar() işlevini doldurun" in capsys.readouterr().err


def test_check_then_inspect(project, capsys):
    fill(project, questions())
    assert run("check", project) == 0
    out = capsys.readouterr().out
    assert "36 parça, 24 soru" in out and "24 / 24" in out and "DİKKAT" not in out
    assert run("inspect", project) == 0
    assert "- Türkçe harfler hiç kullanılmaz: ş→s, ı→i, ğ→g: DOĞRULANDI" in capsys.readouterr().out
    report = (project / "dedektif" / "rapor.md").read_text(encoding="utf-8")
    assert "### Türkçe harfler hiç kullanılmaz" in report
    assert "“çığlık ğçığlık” → “ciglik gciglik”" in report
    assert "**yazim_duzeltme:**" in report and "**kucuk_harfe_cevir:**" in report
    assert "ş→s, ı→i, ğ→g: ortalama 24 kaybın 24 tanesi geri geldi, 0 soru bozuldu." in report
    assert "- kucuk_harfe_cevir: Türkçe harfler hiç" in report  # işe yaramayan da yazılır
    assert "### İki kelime bitişik" in report  # "Iki" değil
    # Sorular zaten küçük harfli ve noktasız: bu bozulmalar onları değiştirmez.
    absent = report.split("değiştirmediği için sınanmadı: ")[1].split("\n")[0]
    assert absent.endswith("noktalama işaretleri yazılmaz; bütün harfler küçük yazılır.")
    # Yalnızca kullanıcının klasörüne yazılır.
    names = {p.name for p in (project / "dedektif").iterdir()} - {"__pycache__"}
    assert names == {"arama.py", "sorular.csv", "duzeltme.py", "rapor.md", "rapor.json"}


def test_few_questions_are_warned_before_measuring(project, capsys):
    fill(project, questions(5))
    assert run("check", project) == 0
    assert "DİKKAT Düzgün yazımda bulunan soru 5; en az 20" in capsys.readouterr().out


def test_wrong_labels_are_noticed(project, capsys):
    fill(project, "soru,dogru\nkonu3 konu4 konu5 konu6 konu7,20")
    assert run("check", project) == 1
    assert "aynı kimlikleri" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("bridge", "message"),
    [
        ("def ara(soru, limit): return []", "şu işlev yok: parcalar"),
        ("import olmayan_paket", "No module named 'olmayan_paket'"),
        (BRIDGE.replace("bul(soru)[:limit]", "['x9']"), "veri setinde olmayan parça kimliği: 'x9'"),
        (BRIDGE.replace("{p.kimlik: p.metin for p in PARCALAR}", "{}"), "hiç metin döndürmedi"),
    ],
)
def test_broken_bridge_explains_itself(project, capsys, bridge, message):
    fill(project, questions(), bridge)
    assert run("check", project) == 1
    assert message in capsys.readouterr().err


def test_commands_that_do_not_apply(project, capsys):
    fill(project, questions())
    assert main(["learn", "--project", str(project)]) == 1
    assert main(["baseline", "--project", str(project), "--memory", "deneyim"]) == 1
    assert "henüz kullanılamıyor" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("question,answer\na,b", "şu sütun yok: dogru, soru"),
        ("soru,dogru\n", "boş. Her satıra(.|\n)*yanik-1"),
        ("soru,dogru\nyanık?,yanik-2", "satır 2(.|\n)*'yanik-2' yok; şunu mu.*'yanik-1'"),
        ("soru,dogru\nyanık?,", "satır 2: soru ya da doğru parça boş"),
        ("soru,dogru\nyanık?,yanik-1\nyanık?,sok", "satır 3: bu soru satır 2 ile aynı"),
        ("soru,dogru\nyanık, su mu?,yanik-1", "satır 2: fazladan ayırıcı(.|\n)*çift tırnak"),
    ],
)
def test_question_file_errors_show_the_line(tmp_path, content, message):
    path = tmp_path / "sorular.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(LocalError, match=message):
        build_dataset({"yanik-1": "yanık", "sok": "şok"}, path)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1254"])
def test_excel_files_are_read(tmp_path, encoding):
    path = tmp_path / "sorular.csv"
    path.write_bytes("soru;dogru\r\nYanığa ne yapılır?;yanik | sok\r\n;\r\n".encode(encoding))
    dataset = build_dataset({"yanik": "a", "sok": "b"}, path)
    assert [q.text for q in dataset.queries.values()] == ["Yanığa ne yapılır?"]
    assert list(dataset.qrels.values()) == [frozenset({"yanik", "sok"})]


def test_python_of_the_project_is_preferred(tmp_path, monkeypatch):
    monkeypatch.setenv("VIRTUAL_ENV", sys.prefix)  # `uv run` bizim ortamımızı açık gösterir
    assert not find_python(tmp_path).startswith(str(tmp_path))
    for folder in (".venv", "acik"):
        (tmp_path / folder / "bin").mkdir(parents=True)
        (tmp_path / folder / "bin" / "python").touch()
    assert Path(find_python(tmp_path)) == tmp_path / ".venv" / "bin" / "python"
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "acik"))
    assert Path(find_python(tmp_path)) == tmp_path / "acik" / "bin" / "python"


def test_report_keeps_single_weaknesses_and_fixes(make_lab):
    lab = make_lab()
    lab.run(["ascii"])
    lab.run(["ascii", "gundelik"])  # ascii tek başına yeterli: ayrıca yazılmaz
    lab.run(["noktalamasiz"])
    fixes = [Finding(("ascii",), (fix,)) for fix in lab.allowed_fixes]
    assert user_findings(lab) == [Finding(("ascii",)), *fixes]


def test_unconfirmed_loss_is_not_called_harmless(make_lab):
    lab = make_lab()
    lab.run(["ascii"])
    report = plain_report("x", lab, [Finding(("ascii",))], [Verdict(4, 0.2)], ["az soru"])
    quiet = report.split("## Belirgin açık görülmeyen yazımlar")[1]
    assert "yeni denemelerde doğrulanmayanlar\n\n- Türkçe harfler hiç" in report
    assert "Türkçe harfler hiç" not in quiet.split("Bütçe")[0]
    assert "> **Dikkat:** az soru" in report


def test_report_names_weaknesses_whose_fix_was_not_tried(make_lab):
    lab = make_lab()
    lab.run(["ascii"])
    weak, fixed = Finding(("ascii",)), Finding(("ascii",), ("yazim_duzeltme",))
    title = "şu açıklarda düzeltme denenmedi:\n\n- Türkçe harfler hiç"
    assert title in plain_report("x", lab, [weak], [Verdict(4, 3)], [])
    works = Verdict(4, 3, fix=FixEffect(3, 0, 0, 0))
    assert title not in plain_report("x", lab, [weak, fixed], [Verdict(4, 3), works], [])


def test_report_opens_with_what_to_do(project):
    fill(project, questions())
    assert run("inspect", project) == 0
    report = (project / "dedektif" / "rapor.md").read_text(encoding="utf-8")
    summary = report.split("## Özet: ne yapmalı?")[1].split("## Bulunan açıklar")[0]
    assert "**En büyük açık:** Bütün harfler BÜYÜK yazılır" in summary
    assert "**Önce bunu yapın:** `dedektif/duzeltme.py`" in summary
    assert "i̇" not in report  # Python'un lower() işlevi İ harfini bozar


def test_check_warns_about_repeated_passages(project, capsys):
    fill(project, questions())
    assert run("check", project) == 0
    assert "birden çok kez" not in capsys.readouterr().out
    twice = BRIDGE.replace("bul(soru)[:limit]", "[k for k in bul(soru) for _ in '12'][:limit]")
    fill(project, questions(), twice)
    assert run("check", project) == 0
    assert "aynı kimlik birden çok kez" in capsys.readouterr().out


def test_runner_needs_only_the_standard_library():
    source = local.RUNNER.read_text(encoding="utf-8")
    assert "rag_dedektifi" not in source.replace("Anlaşma: external.py", "")


def test_search_limit_is_never_exceeded(project, capsys):
    counter = "\nimport pathlib\ndef ara(soru, limit):\n    with open('sayac.txt', 'a') as d:\n"
    counter += "        d.write('x')\n    return bul(soru)[:limit]\n"
    fill(project, questions(), BRIDGE + counter)
    assert run("inspect", project, "--max-searches", "250") == 0
    assert (project / "sayac.txt").stat().st_size <= 250
    out = capsys.readouterr().out
    report = (project / "dedektif" / "rapor.md").read_text(encoding="utf-8")
    assert "Arama sınırı (250) dolduğu için sınanamayanlar" in out
    assert "Arama sınırı (250) dolduğu için sınanamayanlar" in report
    assert "DOĞRULANDI" in report  # sınıra kadar yapılanlar boşa gitmez
    assert run("inspect", project, "--max-searches", "50") == 1
    assert "en az 120 olmalı" in capsys.readouterr().err


def test_demo_runs_without_any_setup(tmp_path, capsys):
    target = tmp_path / "ornek"
    assert main(["demo", str(target)]) == 0
    assert "- Türkçe harfler hiç kullanılmaz: ş→s, ı→i, ğ→g: DOĞRULANDI" in capsys.readouterr().out
    assert (target / "dedektif" / "rapor.md").exists()
    assert not (local.EXAMPLE / "dedektif" / "rapor.md").exists()  # paketin içi kirlenmez
    assert main(["demo", str(target)]) == 1
    assert "zaten var" in capsys.readouterr().err


def test_closed_service_gives_a_hint(project, capsys):
    bridge = (
        BRIDGE + "\ndef ara(soru, limit):\n    raise ConnectionRefusedError('Connection refused')"
    )
    fill(project, questions(), bridge)
    assert run("check", project) == 1
    assert "servisi açık mı" in capsys.readouterr().err


def test_passages_may_come_as_pairs_that_share_an_id(project, capsys):
    """Etiketler sayfa düzeyindeyse bir kimliğin birden çok parçası olur."""
    pairs = """
from arama import PARCALAR, bul

def parcalar():
    return [(f"s{p.kimlik // 2}", p.metin) for p in PARCALAR]

def ara(soru, limit):
    return [f"s{k // 2}" for k in bul(soru)]
"""
    rows = "".join(f"konu{n},s{n // 2}\n" for n in range(24))
    fill(project, "soru,dogru\n" + rows, pairs)
    assert run("check", project) == 0
    out = capsys.readouterr().out
    assert "18 parça, 24 soru" in out
    assert "24 / 24" in out


SOLID = """
from arama import PARCALAR
YERI = {f"konu{p.kimlik}": p.kimlik for p in PARCALAR}

def parcalar():
    return {p.kimlik: p.metin for p in PARCALAR}

def ara(soru, limit):
    import re
    return [int(re.search(r"[0-9]+", soru)[0])]  # yalnızca sayıya bakar: yazım bozulsa da bulur
"""


def test_solid_project_is_not_called_free_of_weaknesses(project, capsys):
    """24 soruda hiç kayıp yok; rapor yine de neyin gözden kaçabileceğini söylemeli."""
    rows = "".join(f"şu konu {n} nedir?,{n}\n" for n in range(24))
    fill(project, "soru,dogru\n" + rows, SOLID)
    assert run("inspect", project) == 0
    out = capsys.readouterr().out
    report = (project / "dedektif" / "rapor.md").read_text("utf-8")
    for text in (out, report):
        assert "Bu 24 soruyla, en az %10 kaybettiren bir açık bulunamadı." in text
        assert "açık yok demek değildir" in text and "%14 olabilir" in text
        assert "en az 35 soru gerekir" in text
    # "konu" ve "nedir" okunduğu gibi yazılır: bu bozulma hiçbir soruyu değiştirmez.
    assert "sınanmadı: kelime okunduğu gibi yazılır" in report
    assert "Bütün harfler BÜYÜK yazılır | 24 / 24 | 0 / 24 | %14 |" in report


def test_suspected_loss_is_reported_as_unconfirmed(make_lab):
    lab = make_lab()
    lab.run(["ascii"])
    assert "bir açık doğrulanmadı." in nothing_found(lab)


def test_upper_limit_rarely_understates_the_real_loss():
    """Tam olasılıkla: gerçek kayıp, yazdığımız üst sınırı en çok %5 olasılıkla aşar."""
    for total in (20, 27, 35, 60, 150):
        highest = [wilson_interval(lost, total)[1] for lost in range(total + 1)]
        for real in (n / 100 for n in range(2, 60)):
            chance = sum(
                math.comb(total, lost) * real**lost * (1 - real) ** (total - lost)
                for lost in range(total + 1)
                if highest[lost] < real
            )
            assert chance < 0.05
    assert questions_needed() == 35
