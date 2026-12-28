"""Projenin aramasını tahmin eder: hangi işlev aramayı yapıyor, hangi kütüphane kullanılıyor?

Kodu çalıştırmaz ve içe aktarmaz; yalnızca okur (`ast`). Sonuç bir öneridir, kullanıcı denetler.
"""

import ast
import os
import re
import warnings
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

_SKIP = {"node_modules", "venv", "env", "site-packages", "__pycache__", "dedektif", "build", "dist"}
_MAX_FILES, _MAX_BYTES = 3000, 1_000_000
_QUESTION = re.compile(
    r"^(user_?|raw_?|search_?)?(query|question|soru|sorgu|q)(_?(text|str|metni))?$"
)
_LIMIT = re.compile(r"^(top_?k|k|limit|n|top_?n|n_results|max_results|num_results|kac|adet)$")
_EXACT = {"search", "retrieve", "ara", "getir", "similarity_search", "hybrid_search"}
_EXACT |= {"semantic_search", "vector_search", "get_relevant_documents", "retriever", "sorgula"}
_LIKELY = re.compile(
    r"search|retriev|similar|^ara_|_ara$|getir|^bul|_bul$|^query|^hybrid|^rank|^sorgula|benzer"
    r"|^(get|find|fetch|select|top)_\w*(chunk|passage|document|context|match|result)"
)
_OTHER_JOB = re.compile(r"web|google|internet|sql|cache|log|history|eval|test|print|build|prompt")
_HOME = re.compile(r"retriev|search|rag|arama|index|store|knowledge")
_SIDE = re.compile(
    r"(^|/)(tests?|examples?|scripts?|eval\w*|bench\w*|notebooks?|demos?|docs?)/|test_"
)

LIBRARIES = {
    "langchain_chroma": "langchain-chroma",
    "langchain_faiss": "langchain-faiss",
    "chromadb": "chroma",
    "faiss": "faiss",
    "qdrant_client": "qdrant",
    "rank_bm25": "bm25",
    "bm25s": "bm25",
}


@dataclass(frozen=True)
class Candidate:
    path: str  # projeye göre, "/" ile
    line: int
    owner: str  # sınıf adı; işlev modül düzeyindeyse boş
    name: str
    arguments: tuple[str, ...]
    score: int

    @property
    def title(self) -> str:
        owner = f"{self.owner}." if self.owner else ""
        return f"{self.path}:{self.line}  {owner}{self.name}({', '.join(self.arguments)})"


@dataclass(frozen=True)
class Scan:
    candidates: list[Candidate]
    libraries: dict[str, str]  # kütüphane → ilk görüldüğü yer
    files: int
    notebooks: int


def _python_files(project: Path) -> Iterator[Path]:
    for folder, folders, files in os.walk(project):
        folders[:] = sorted(d for d in folders if d not in _SKIP and not d.startswith("."))
        for name in sorted(files):
            path = Path(folder) / name
            if path.suffix in (".py", ".ipynb") and not path.is_symlink():
                yield path


def _parse(path: Path) -> ast.Module | None:
    try:
        if path.stat().st_size > _MAX_BYTES:
            return None
        with warnings.catch_warnings():  # projenin kendi uyarıları kullanıcıyı ilgilendirmez
            warnings.simplefilter("ignore")
            return ast.parse(path.read_text(encoding="utf-8-sig", errors="replace"))
    except (OSError, SyntaxError, ValueError, RecursionError):
        return None


def _is_empty(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Yalnızca söz veren işlev: Protocol, soyut sınıf ya da doldurulmamış şablon."""
    rest = [
        n for n in node.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))
    ]
    return all(isinstance(n, (ast.Pass, ast.Raise)) for n in rest)


def _score(path: str, owner: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> int | None:
    """Aramaya benzemiyorsa None. Yüksek puan önce gösterilir."""
    name = node.name.lower().strip("_")
    names = [a.arg for a in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]]
    names = [a.lower() for a in names if a not in ("self", "cls")]
    if name not in _EXACT and not _LIKELY.search(name):
        return None
    if not any(_QUESTION.match(a) for a in names) or _is_empty(node):
        return None
    score = 4 if name in _EXACT else 2
    score += 2 if _QUESTION.match(names[0]) else 0
    score += 2 if any(_LIMIT.match(a) for a in names) else 0
    score += 1 if _HOME.search(owner.lower()) else 0
    score += 1 if _HOME.search(path.lower()) else 0
    score -= 3 if _OTHER_JOB.search(name) or _OTHER_JOB.search(owner.lower()) else 0
    score -= 4 if _SIDE.search(path.lower()) else 0
    score -= 2 if node.name.startswith("_") else 0
    score -= 3 if any(isinstance(d, ast.Call) for d in node.decorator_list) else 0  # @app.get(...)
    return score


def _libraries(node: ast.AST) -> Iterator[str]:
    if isinstance(node, ast.Import):
        modules = [alias.name.split(".")[0] for alias in node.names]
    elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
        root, names = node.module.split(".")[0], {alias.name for alias in node.names}
        modules = [root]
        if root in ("langchain", "langchain_community") and "vectorstores" in node.module:
            modules = [f"langchain_{n.lower()}" for n in names & {"Chroma", "FAISS"}]
    else:
        return
    yield from (LIBRARIES[name] for name in modules if name in LIBRARIES)


def scan(project: Path) -> Scan:
    candidates, libraries, files, notebooks = [], {}, 0, 0
    for path in _python_files(project):
        if path.suffix == ".ipynb":
            notebooks += 1
            continue
        files += 1
        if files > _MAX_FILES:
            break
        tree = _parse(path)
        if tree is None:
            continue
        place = path.relative_to(project).as_posix()
        for node in ast.walk(tree):
            for library in _libraries(node):
                if library not in libraries and not _SIDE.search(place.lower()):
                    libraries[library] = f"{place}:{node.lineno}"
        owners = [("", tree), *((n.name, n) for n in ast.walk(tree) if isinstance(n, ast.ClassDef))]
        for owner, body in owners:
            for node in body.body:
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                score = _score(place, owner, node)
                if score is not None and score > 0:
                    arguments = [a.arg for a in [*node.args.args, *node.args.kwonlyargs]]
                    shown = tuple(a for a in arguments if a not in ("self", "cls"))
                    candidates.append(Candidate(place, node.lineno, owner, node.name, shown, score))
    # Test ve deneme dosyalarındaki sahte aramalar yalnızca başka aday yoksa gösterilir.
    main = [c for c in candidates if not _SIDE.search(c.path.lower())]
    candidates = main or candidates
    candidates.sort(key=lambda c: (-c.score, c.path.count("/"), c.path, c.line))
    return Scan(candidates, libraries, files, notebooks)
