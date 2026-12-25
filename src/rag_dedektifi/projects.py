"""Bağlanan dış projelerin tanımları: `projeler/<ad>/proje.toml`.

    kaynak = "https://github.com/..."   projenin deposu
    commit = "..."                      sabit sürüm; proje değişince ölçüm sessizce kaymaz
    veri = "data/..."                   sorular ve parçalar buraya yazılır

    [aramalar]                          projenin arama biçimleri; ilki varsayılandır
    bm25 = ["uv", "run", ..., "{proje}/arama.py"]

    [turler]                            her aramanın türü: kelime, anlamsal veya hibrit
    bm25 = "kelime"

Aynı klasördeki `veri.py` projenin verisini bizim düzenimize çevirir, `arama.py` ise projenin
kendi ortamında çalışıp aramasını çağıran köprüdür.
"""

import runpy
import subprocess
import tomllib
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

from rag_dedektifi.experience import KINDS
from rag_dedektifi.external import ExternalSearch

CHECKOUTS = Path("dis")


class ProjectError(ValueError):
    """Proje tanımındaki, dosya adıyla bildirilen hata."""


@dataclass(frozen=True)
class Project:
    name: str
    folder: Path
    url: str
    commit: str
    dataset: Path
    searches: dict[str, list[str]]
    kinds: dict[str, str]

    @property
    def checkout(self) -> Path:
        return CHECKOUTS / self.name


def load_project(folder: Path) -> Project:
    folder = folder.resolve()
    path = folder / "proje.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        project = Project(
            name=folder.name,
            folder=folder,
            url=data["kaynak"],
            commit=data["commit"],
            dataset=Path(data["veri"]),
            searches=dict(data["aramalar"]),
            kinds={name: data["turler"][name] for name in data["aramalar"]},
        )
    except FileNotFoundError as error:
        raise ProjectError(f"{path}: dosya bulunamadı") from error
    except tomllib.TOMLDecodeError as error:
        raise ProjectError(f"{path}: {error}") from error
    except KeyError as error:
        raise ProjectError(f"{path}: {error} alanı eksik") from error
    if not project.searches:
        raise ProjectError(f"{path}: en az bir arama tanımlanmalı")
    if unknown := set(project.kinds.values()) - set(KINDS):
        raise ProjectError(f"{path}: bilinmeyen tür {sorted(unknown)}; {KINDS} içinden olmalı")
    return project


def fetch_commit(folder: Path, url: str, commit: str) -> None:
    """Depoyu yalnızca istenen commit'iyle `folder` içine indirir."""

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=folder, check=True)

    folder.mkdir(parents=True, exist_ok=True)
    git("init", "--quiet")
    git("fetch", "--quiet", "--depth", "1", url, commit)
    git("checkout", "--quiet", "FETCH_HEAD")


def connect(project: Project) -> None:
    """Projeyi indirir ve veri setini yazar. Projenin kodunu çalıştırmaz."""
    fetch_commit(project.checkout, project.url, project.commit)
    runpy.run_path(str(project.folder / "veri.py"))["yaz"](project.checkout, project.dataset)


def open_search(project: Project, name: str, known_ids: Collection[str]) -> ExternalSearch:
    """Projenin aramasını kendi ortamında başlatır. Projenin kodu burada çalışır."""
    if name not in project.searches:
        raise ProjectError(f"{project.name}: arama bulunamadı '{name}' ({list(project.searches)})")
    if not project.checkout.exists():
        raise ProjectError(f"{project.name} indirilmemiş; önce connect komutunu çalıştırın")
    filled = [part.replace("{proje}", str(project.folder)) for part in project.searches[name]]
    return ExternalSearch(filled, project.checkout, known_ids)
