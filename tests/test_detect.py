import ast

import pytest

from rag_dedektifi.cli import main
from rag_dedektifi.detect import SNIPPETS, scan, suggestions

RETRIEVER = """
import chromadb

class Retriever:
    def search(self, query, top_k=5):
        return self._bm25_search(query, top_k)

    def _bm25_search(self, query, top_k):
        return []

    def add(self, texts):
        return None
"""


def write(folder, files):
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


def names(folder):
    return [f"{c.owner}.{c.name}".strip(".") for c in scan(folder).candidates]


def code(text):
    """Önerilen satırların açıklama işareti kaldırılmış hali."""
    draft = text.split("İlki için bir başlangıç:")[1]
    lines = [line[2:] for line in draft.split("\n") if line.startswith("#   ")]
    return "\n".join(line[2:] for line in lines)


def test_best_function_comes_first_and_tests_are_ignored(tmp_path):
    write(
        tmp_path,
        {
            "src/motor/retriever.py": RETRIEVER,
            "src/motor/web.py": "def web_search(query, limit):\n    return query\n",
            "tests/test_x.py": "class Fake:\n    def search(self, query, k):\n        return []\n",
            ".venv/lib/y.py": "def search(query, k):\n    return []\n",
        },
    )
    assert names(tmp_path)[0] == "Retriever.search"
    assert "Fake.search" not in names(tmp_path) and "search" not in names(tmp_path)
    assert scan(tmp_path).libraries == {"chroma": "src/motor/retriever.py:2"}


@pytest.mark.parametrize(
    "text",
    [
        "def search(query, k):\n    raise NotImplementedError\n",  # yalnızca şablon
        "def search(vector, k):\n    return []\n",  # soru almıyor
        "def answer(question):\n    return question\n",
        "bu python değil (",
        "",
    ],
)
def test_nothing_is_invented(tmp_path, text):
    write(tmp_path, {"a.py": text})
    assert names(tmp_path) == [] and suggestions(scan(tmp_path)) == ""


def test_project_code_is_never_run(tmp_path):
    marker = tmp_path / "calisti"
    write(tmp_path, {"a.py": f"open({str(marker)!r}, 'w')\ndef search(query, k):\n    return []\n"})
    assert names(tmp_path) == ["search"] and not marker.exists()


def test_bom_and_project_own_import_path(tmp_path):
    write(
        tmp_path,
        {
            "backend/app/arama.py": "\ufeffdef ara(baglanti, soru, k=5):\n    return []\n",
            "backend/main.py": "from app.arama import ara\n",
        },
    )
    text = suggestions(scan(tmp_path))
    assert 'sys.path.insert(0, "backend")' in text
    assert "from app.arama import ara as projenin_aramasi" in text  # ara() kendini çağırmaz
    assert "projenin_aramasi(..., soru=soru, k=limit)" in text
    ast.parse(code(text))


def test_every_snippet_is_valid_and_defines_both_functions():
    for snippet in SNIPPETS.values():
        defined = [n.name for n in ast.parse(snippet).body if isinstance(n, ast.FunctionDef)]
        assert defined == ["parcalar", "ara"]


def test_init_shows_what_it_found_and_keeps_the_template(tmp_path, capsys):
    write(tmp_path, {"motor.py": RETRIEVER})
    assert main(["init", str(tmp_path)]) == 0
    assert "Retriever.search(query, top_k)" in capsys.readouterr().out
    bridge = (tmp_path / "dedektif/arama.py").read_text(encoding="utf-8")
    ast.parse(bridge)
    assert "raise NotImplementedError" in bridge and "# İlki için bir başlangıç:" in bridge
    assert main(["check", str(tmp_path)]) == 1  # öneri kendiliğinden çalıştırılmaz
    assert "doldurun" in capsys.readouterr().err


def test_init_says_when_nothing_is_found(tmp_path, capsys):
    write(tmp_path, {"a.py": "x = 1\n", "b.ipynb": "{}"})
    assert main(["init", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "bulunamadı" in out and ".ipynb" in out
