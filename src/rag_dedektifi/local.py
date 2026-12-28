"""Kullanıcının kendi bilgisayarındaki projesi: `<proje>/dedektif/` içinde iki dosya.

    arama.py      parcalar() → {kimlik: metin}   ve   ara(soru, limit) → sıralı kimlikler
    sorular.csv   soru,dogru                     birden çok doğru parça | ile ayrılır

Hiçbir şey indirilmez ve dışarı gönderilmez; projenin aramasını kendi Python'u çalıştırır.
"""

import csv
import difflib
import io
import os
import shutil
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from rag_dedektifi.dataset import Dataset, Passage, Query
from rag_dedektifi.external import ExternalSearch

FOLDER = "dedektif"
EXAMPLE = Path(__file__).with_name("ornek")
RUNNER = Path(__file__).with_name("kosucu.py")
MIN_FOUND = 20  # bundan az soruda tek bir soru bile %5'ten fazla eder
MIN_PASSAGES = 34  # ilk 5'e rastgele parça koymak soruların en çok %15'ini bulsun

SEARCH_TEMPLATE = '''"""RAG Dedektifi'nin projenizin aramasını çağırdığı yer. İki işlevi doldurun.

Bu dosya projenizin ana klasöründe, projenizin Python'uyla çalışır; kendi modüllerinizi
her zamanki gibi içe aktarabilirsiniz: from benim_projem.arama import retriever
"""


def parcalar():
    """Aranan bütün parçalar: {kimlik: metin}. Kimlik, ara() işlevinin döndürdüğüyle aynı olmalı."""
    raise NotImplementedError("dedektif/arama.py içindeki parcalar() işlevini doldurun")
    # Örnek: return {p.id: p.text for p in retriever.chunks}


def ara(soru, limit):
    """En iyiden başlayarak en çok `limit` parçanın kimliği. (kimlik, puan) çiftleri de olur."""
    raise NotImplementedError("dedektif/arama.py içindeki ara() işlevini doldurun")
    # Örnek: return [p.id for p in retriever.search(soru, top_k=limit)]
'''
QUESTIONS_TEMPLATE = "soru,dogru\n"


class LocalError(ValueError):
    """Kullanıcının dosyalarındaki, nasıl düzeltileceği yazılı hata."""


def is_local(project: Path | None) -> bool:
    return project is not None and (project / FOLDER).is_dir()


def create(project: Path, hints: str = "") -> list[Path]:
    """Doldurulacak iki dosyayı yazar. Var olan dosyaya dokunmaz.

    `hints`: projeye göre öneriler, açıklama satırları olarak arama.py dosyasının sonuna eklenir.
    """
    if not project.is_dir():
        raise LocalError(f"{project} diye bir klasör yok; projenizin ana klasörünü yazın")
    folder = project / FOLDER
    folder.mkdir(exist_ok=True)
    created = []
    for name, content in (
        ("arama.py", SEARCH_TEMPLATE + hints),
        ("sorular.csv", QUESTIONS_TEMPLATE),
    ):
        path = folder / name
        if not path.exists():
            path.write_text(content, encoding="utf-8")
            created.append(path)
    return created


def copy_example(target: Path) -> None:
    """Hazır örnek projeyi yazar: kurgusal kütüphane kuralları, basit bir arama, 27 soru."""
    if target.exists():
        raise LocalError(f"{target} zaten var; başka bir klasör adı verin")
    shutil.copytree(EXAMPLE, target, ignore=shutil.ignore_patterns("__pycache__"))


def find_python(project: Path) -> str:
    """Projenin paketlerinin kurulu olduğu Python: açık sanal ortam, projenin ortamı, sistem."""
    active = os.environ.get("VIRTUAL_ENV")
    environments = [Path(active)] if active and Path(active) != Path(sys.prefix) else []
    for environment in [*environments, project / ".venv", project / "venv"]:
        for name in ("bin/python", "Scripts/python.exe"):
            if (environment / name).exists():
                return str(environment / name)
    # Windows'ta python3, Microsoft Store'u açan boş bir kısayol olabilir.
    names = ("python", "python3") if os.name == "nt" else ("python3", "python")
    return next(filter(None, map(shutil.which, names)), sys.executable)


def open_local(project: Path, python: str | None = None) -> ExternalSearch:
    path = project.resolve() / FOLDER / "arama.py"
    if not path.exists():
        raise LocalError(f"{path} yok; önce: rag-dedektifi init {project}")
    python = python or find_python(project.resolve())
    return ExternalSearch([python, str(RUNNER), str(path)], project.resolve(), ())


Table = tuple[list[tuple[int, dict[str, str]]], list[str], str, str]


def read_table(path: Path, required: Sequence[str]) -> Table:
    """([(satır numarası, hücreler)], sütunlar, ayırıcı, kodlama). Excel dosyalarını da okur."""
    if not path.exists():
        raise LocalError(f"{path} yok; önce: rag-dedektifi init {path.parent.parent}")
    raw, encoding = path.read_bytes(), "utf-8"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        encoding = "cp1254"  # Türkçe Windows'ta Excel'in varsayılanı
        text = raw.decode(encoding, errors="replace")
    header = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=header.count)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    columns = [(name or "").strip() for name in reader.fieldnames or []]
    if missing := set(required) - set(columns):
        raise LocalError(
            f"{path.name}: ilk satırda şu sütun yok: {', '.join(sorted(missing))}. "
            f"İlk satır şöyle olmalı: {','.join(required)}"
        )
    rows = []
    for row in reader:
        if row.pop(None, None):
            raise LocalError(
                f"{path.name}, satır {reader.line_num}: fazladan ayırıcı var. İçinde '{delimiter}' "
                "geçen soruyu çift tırnak içine alın"
            )
        cells = {(k or "").strip(): (v or "").strip() for k, v in row.items()}
        rows.append((reader.line_num, cells))
    return rows, columns, delimiter, encoding


def _read_rows(path: Path) -> list[tuple[int, str, str]]:
    """(satır numarası, soru, doğru parçalar)."""
    rows = read_table(path, ("soru", "dogru"))[0]
    return [(n, row["soru"], row["dogru"]) for n, row in rows if row["soru"] or row["dogru"]]


def build_dataset(texts: Mapping[str, str], questions: Path) -> Dataset:
    """Parçalarla soru dosyasını birleştirir; hataların hepsini bir kerede söyler."""
    corpus = {i: Passage(i, "", text) for i, text in texts.items() if text.strip()}
    if not corpus:
        raise LocalError("parcalar() hiç metin döndürmedi; {kimlik: metin} sözlüğü döndürmeli")
    queries, qrels, seen, problems = {}, {}, {}, []
    for line, question, correct in _read_rows(questions):
        where = f"{questions.name}, satır {line}"
        ids = [part.strip() for part in correct.split("|") if part.strip()]
        if not question or not ids:
            problems.append(f"{where}: soru ya da doğru parça boş")
            continue
        if question in seen:
            problems.append(f"{where}: bu soru satır {seen[question]} ile aynı")
            continue
        seen[question] = line
        for unknown in [i for i in ids if i not in corpus]:
            close = difflib.get_close_matches(unknown, corpus, n=1)
            hint = f"; şunu mu demek istediniz: '{close[0]}'" if close else ""
            problems.append(f"{where}: parcalar() içinde '{unknown}' yok{hint}")
        queries[f"s{line}"] = Query(f"s{line}", question, "kesif", "onayli")
        qrels[f"s{line}"] = frozenset(ids)
    if problems:
        more = f"\n... ve {len(problems) - 10} sorun daha" if len(problems) > 10 else ""
        raise LocalError("\n".join(problems[:10]) + more)
    if not queries:
        examples = ", ".join(list(corpus)[:3])
        raise LocalError(
            f"{questions} boş. Her satıra bir soru ve cevabın bulunduğu parçanın kimliğini "
            f"yazın. Projenizdeki kimliklerden örnekler: {examples}. Hazır sorunuz yoksa: "
            "rag-dedektifi questions komutu parça seçer ve yazılan soruları denetler"
        )
    return Dataset(corpus, queries, qrels)


def warnings(found: int, dataset: Dataset) -> list[str]:
    """Ölçülebilen ama sonucu zayıflatan durumlar."""
    notes = []
    if found < MIN_FOUND:
        notes.append(
            f"Düzgün yazımda bulunan soru {found}; en az {MIN_FOUND} öneriyoruz. "
            "Daha azında tek bir soru sonucu değiştirir."
        )
    if len(dataset.corpus) < MIN_PASSAGES:
        notes.append(
            f"Parça sayısı {len(dataset.corpus)}; en az {MIN_PASSAGES} öneriyoruz. "
            "Daha azında doğru parça şans eseri de ilk 5'e girebilir."
        )
    return notes
