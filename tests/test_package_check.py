import importlib.util
import shutil
import tarfile
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "betikler" / "paket_denetle.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("paket_denetle", SCRIPT)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


@pytest.fixture
def packages(tmp_path, monkeypatch):
    """Uydurma depo ve paket; `write` pakete ek dosya koyar."""
    root = tmp_path / "depo"
    (root / "sinav" / "aday").mkdir(parents=True)
    source = 'kaynak = "https://github.com/biri/projesi"\n'
    (root / "sinav" / "aday" / "aday.toml").write_text(source, encoding="utf-8")
    (root / "README.md").write_text("[a](https://ornek.org) [b](#bas)", encoding="utf-8")
    (root / "CHANGELOG.md").write_text("## 1.0.0 (henüz yayımlanmadı)\n", encoding="utf-8")
    monkeypatch.setattr(check, "KOK", root)
    folder = tmp_path / "paket"

    def write(name="rag_dedektifi/a.py", text="x = 1"):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        with zipfile.ZipFile(folder / "rag_dedektifi-1.0.0-py3-none-any.whl", "w") as wheel:
            wheel.writestr(name, text)
        (tmp_path / "LICENSE").write_text("MIT", encoding="utf-8")
        with tarfile.open(folder / "rag_dedektifi-1.0.0.tar.gz", "w:gz") as source:
            source.add(tmp_path / "LICENSE", "rag_dedektifi-1.0.0/LICENSE")
        return folder

    return root, write


def test_clean_package_passes(packages):
    _, write = packages
    assert check.sorunlar(write(), "1.0.0", yayin=False) == []


@pytest.mark.parametrize(
    ("name", "text", "problem"),
    [
        ("sinav/aday/arama.py", "", "beklenmeyen dosya"),
        ("rag_dedektifi/a.py", "# github.com/biri/projesi", "dış proje: biri/projesi"),
    ],
)
def test_other_projects_do_not_leak_into_the_package(packages, name, text, problem):
    _, write = packages
    [found] = check.sorunlar(write(name, text), "1.0.0", yayin=False)
    assert problem in found


def test_version_changelog_and_links_are_checked(packages):
    root, write = packages
    (root / "README.md").write_text("[lisans](LICENSE)", encoding="utf-8")
    found = " ".join(check.sorunlar(write(), "1.0.1", yayin=False))
    assert "beklenen iki dosya yok" in found and "1.0.1 yok" in found
    assert "göreli bağlantı: LICENSE" in found


def test_real_release_needs_a_finished_changelog(packages):
    _, write = packages
    [found] = check.sorunlar(write(), "1.0.0", yayin=True)
    assert "henüz yayımlanmadı" in found
