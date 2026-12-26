"""Depodaki bütün proje tanımları için ortak denetimler. Projeleri indirmez, çalıştırmaz."""

import re
import subprocess
from pathlib import Path

import pytest

from rag_dedektifi.projects import load_project

ROOT = Path(__file__).parents[1]
FOLDERS = sorted(path.parent for path in ROOT.glob("projeler/*/proje.toml"))


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda folder: folder.name)
def test_definition_is_complete_and_pinned(folder):
    project = load_project(folder)
    assert re.fullmatch(r"[0-9a-f]{40}", project.commit)
    assert "Lisans" in (folder / "proje.toml").read_text(encoding="utf-8").splitlines()[0]
    assert "def yaz(kaynak, hedef)" in (folder / "veri.py").read_text(encoding="utf-8")
    for command in project.searches.values():
        bridge = next(part for part in command if part.startswith("{proje}/"))
        assert (folder / bridge.removeprefix("{proje}/")).is_file()


@pytest.mark.parametrize(
    "folder", [f for f in FOLDERS if (f / "arama.py").exists()], ids=lambda folder: folder.name
)
def test_bridge_is_loaded_before_the_code_of_the_project(folder):
    """kopru projenin klasörünü yola ekler; içe aktarmalar yeniden sıralanırsa proje bulunamaz."""
    lines = (folder / "arama.py").read_text(encoding="utf-8").splitlines()
    late = [line for line in lines if line.lstrip().startswith("from ") and "E402" in line]
    assert late[0].startswith("from kopru import calistir")


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda folder: folder.name)
def test_documents_and_questions_of_others_never_enter_the_repository(folder):
    data = load_project(folder).dataset
    if data == Path("data/ilk-yardim"):
        return
    ignored = subprocess.run(
        ["git", "check-ignore", "--quiet", f"{data.as_posix()}/queries.jsonl"], cwd=ROOT
    )
    assert ignored.returncode == 0
