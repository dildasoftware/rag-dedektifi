import subprocess
import sys
from pathlib import Path

import pytest

from rag_dedektifi.cli import main
from rag_dedektifi.external import ExternalError, ExternalSearch
from rag_dedektifi.fixes import with_query_fixes
from rag_dedektifi.projects import ProjectError, load_project

REPO = Path(__file__).parents[1]
BRIDGE = f"import sys; sys.path.insert(0, {str(REPO / 'projeler')!r})\nfrom kopru import calistir\n"
IDS = ["yanik", "sok", "şok#1"]


@pytest.fixture
def start(tmp_path):
    """Verilen kodu, gerçek köprüler gibi ayrı bir Python programı olarak başlatır."""
    opened = []

    def make(code, bridge=True, **options):
        path = tmp_path / "arama.py"
        path.write_text((BRIDGE if bridge else "") + code, encoding="utf-8")
        search = ExternalSearch([sys.executable, str(path)], tmp_path, IDS, **options)
        opened.append(search)
        return search

    yield make
    for search in opened:
        search.close()


def test_results_keep_order_turkish_text_and_limit(start):
    code = """
print("model yükleniyor")
def ara(soru, limit):
    print("proje ekrana yazıyor:", soru)
    dogru = soru == "ŞOK, ığdır\\u2028?" and limit == 2
    return [("şok#1", 3), ("şok#1", 2), ("yanik", 1), ("sok", 0)] if dogru else []
calistir(ara)
"""
    search = start(code)
    assert search.search("ŞOK, ığdır\u2028?", limit=2) == [("şok#1", 3.0), ("yanik", 1.0)]
    assert search.search("başka") == []


def test_repeated_search_is_answered_from_the_first_result(start):
    code = """
sayac = []
def ara(soru, limit):
    sayac.append(soru)
    return [("yanik", len(sayac))]
calistir(ara)
"""
    search = start(code)
    first = search.search("x")
    first.clear()  # çağıranın listeyi değiştirmesi saklanan cevabı bozmamalı
    assert search.search("x") == [("yanik", 1.0)]
    assert search.search("y") == [("yanik", 2.0)]
    assert search.search("x", limit=3) == [("yanik", 3.0)]


def test_project_modules_are_importable(start, tmp_path):
    (tmp_path / "projenin_modulu.py").write_text("KIMLIK = 'sok'", encoding="utf-8")
    code = "from projenin_modulu import KIMLIK\ncalistir(lambda soru, limit: [(KIMLIK, 1)])"
    assert start(code).search("x") == [("sok", 1.0)]


@pytest.mark.parametrize(
    ("code", "bridge", "message"),
    [
        ("calistir(lambda soru, limit: 1 / 0)", True, "ZeroDivisionError"),
        ("calistir(lambda soru, limit: [('yok', 1)])", True, "veri setinde olmayan.*'yok'"),
        ("raise SystemExit('paket eksik')", False, "durdu(.|\n)*paket eksik"),
        ("input(); print('selam')", False, "anlaşılamadı.*selam"),
        ("input(); print('[1]')", False, "anlaşılamadı"),
        ("""input(); print('{"sonuclar": [["sok"]]}')""", False, "anlaşılamadı"),
    ],
)
def test_broken_projects_give_a_clear_error(start, code, bridge, message):
    search = start(code, bridge)
    with pytest.raises(ExternalError, match=message):
        search.search("x")
    with pytest.raises(ExternalError, match="kapalı"):
        search.search("x")


def test_only_the_first_reply_may_be_slow(start):
    code = """
import time
time.sleep(1)
calistir(lambda soru, limit: time.sleep(60 * (soru == "takıl")) or [])
"""
    search = start(code, first_timeout=30, timeout=0.3)
    assert search.search("x") == []
    with pytest.raises(ExternalError, match="cevap vermedi"):
        search.search("takıl")
    assert search._process.poll() is not None  # arkada çalışan program kalmaz


def test_passage_list_does_not_use_up_the_patience_for_the_first_search(start):
    # Gerçek köprüler yerine küçük bir program: dizinini, parça listesinden sonra ilk aramada kurar.
    code = """
import json, sys, time
aranan = 0
for satir in sys.stdin:
    istek = json.loads(satir)
    if "parcalar" in istek:
        cevap = {"parcalar": {"a": "metin"}}
    else:
        aranan += 1
        time.sleep({1: 1, 2: 0}.get(aranan, 60))
        cevap = {"sonuclar": [["a", 1]]}
    print(json.dumps(cevap), flush=True)
"""
    search = start(code, bridge=False, first_timeout=30, timeout=0.3)
    assert search.passages() == {"a": "metin"}
    assert search.search("ilk") == search.search("ikinci") == [("a", 1.0)]
    with pytest.raises(ExternalError, match="cevap vermedi"):
        search.search("üçüncü")


def test_missing_program_is_reported(tmp_path):
    with pytest.raises(ExternalError, match="başlatılamadı"):
        ExternalSearch(["boyle-bir-program-yok"], tmp_path, IDS)


def test_query_fixes_leave_documents_alone(dataset):
    class Echo:
        def search(self, query, limit=10):
            return [(query, 1.0)]

    def sent(query, *fixes):
        return with_query_fixes(dataset.corpus, Echo(), fixes).search(query)[0][0]

    assert sent("SICAK YANIK") == "SICAK YANIK"
    assert sent("SICAK YANIK", "kucuk_harfe_cevir") == "sıcak yanık"
    assert sent("YANIK bolgeyi", "yazim_duzeltme", "kucuk_harfe_cevir") == "yanık bölgeyi"
    with pytest.raises(ValueError, match="hibrit"):
        sent("x", "hibrit")


@pytest.mark.parametrize("name", sorted(p.parent.name for p in REPO.glob("projeler/*/proje.toml")))
def test_shipped_projects_are_complete(name):
    project = load_project(REPO / "projeler" / name)
    assert len(project.commit) == 40 and project.searches
    assert (project.folder / "veri.py").exists()


def test_project_errors_name_the_file(tmp_path):
    with pytest.raises(ProjectError, match="proje.toml: dosya bulunamadı"):
        load_project(tmp_path)
    (tmp_path / "proje.toml").write_text('kaynak = "x"', encoding="utf-8")
    with pytest.raises(ProjectError, match="commit"):
        load_project(tmp_path)


def test_connect_then_measure_a_project(tmp_path, monkeypatch, capsys):
    """Yerel bir git deposunu dış proje gibi bağlar ve bütün komutları onunla çalıştırır."""
    source = tmp_path / "kaynak"
    source.mkdir()
    (source / "motor.py").write_text(
        "def ara(s, n):\n    return [('m1', 1)] if 'YANIK' not in s else []", encoding="utf-8"
    )

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        done = subprocess.run(
            ["git", *identity, *args], cwd=source, check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "ilk")
    folder = tmp_path / "projeler" / "ornek"
    folder.mkdir(parents=True)
    (folder / "arama.py").write_text(BRIDGE + "from motor import ara\ncalistir(ara)", "utf-8")
    (folder / "veri.py").write_text(
        """
from rag_dedektifi.dataset import write_dataset
def yaz(kaynak, hedef):
    assert (kaynak / "motor.py").exists()
    write_dataset(hedef, {
        "corpus.jsonl": [{"_id": "m1", "title": "Yanık", "text": "suya tutun"}],
        "queries.jsonl": [{"_id": "s", "text": "yanık?", "split": "kesif", "status": "onayli"}],
        "qrels/test.jsonl": [{"query-id": "s", "corpus-id": "m1", "score": 1}],
    })
""",
        encoding="utf-8",
    )
    python = Path(sys.executable).as_posix()
    (folder / "proje.toml").write_text(
        f"kaynak = {source.as_posix()!r}\ncommit = {git('rev-parse', 'HEAD')!r}\n"
        f"veri = 'data/ornek'\n[aramalar]\nkelime = [{python!r}, '{{proje}}/arama.py']\n"
        "[turler]\nkelime = 'kelime'\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    assert main(["evaluate", "--project", str(folder)]) == 1
    assert "dosya bulunamadı" in capsys.readouterr().err
    assert main(["connect", str(folder)]) == 0
    assert main(["connect", str(folder)]) == 0  # ikinci kez de sorunsuz
    assert main(["evaluate", "--project", str(folder), "--search", "yok"]) == 1
    assert "arama bulunamadı 'yok'" in capsys.readouterr().err
    assert main(["evaluate", "--project", str(folder)]) == 0
    assert "ornek / dis-kelime / kesif: 1 soru" in capsys.readouterr().out
    assert main(["baseline", "--project", str(folder), "--repeats", "1"]) == 0
    report = (tmp_path / "results" / "basit-ornek-dis-kelime-b15.json").read_text(encoding="utf-8")
    assert "buyuk_harf (düzeltme: kucuk_harfe_cevir): DOĞRULANDI" in report
    assert main(["learn", "--project", str(folder)]) == 0
    assert (tmp_path / "deneyim" / "ornek-dis-kelime.json").exists()
    capsys.readouterr()
    assert (
        main(["baseline", "--project", str(folder), "--repeats", "1", "--memory", "deneyim"]) == 0
    )
    output = capsys.readouterr().out
    assert "kullanılabilir deneyim yok" in output  # kendi veri setinin deneyimi sayılmaz
    assert "adimli-hafiza" in output

    monkeypatch.setattr(
        "rag_dedektifi.cli.run_agent", lambda dataset, args: print(args.memory) or 0
    )
    agent = ["agent", "--llm", "x", "--project", str(folder)]
    assert main(agent) == 0 and main([*agent, "--memory", "deneyim"]) == 0
    assert capsys.readouterr().out.split() == ["None", "deneyim"]
