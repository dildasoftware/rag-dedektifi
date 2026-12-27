import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "betikler" / "soru_kayit.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("soru_kayit", SCRIPT)
registry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(registry)


def test_only_a_pushed_digest_unlocks_the_unchanged_file(tmp_path):
    def git(*command):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", *identity, *command], cwd=tmp_path, check=True, capture_output=True)

    questions = tmp_path / "sorular.csv"
    questions.write_text("soru,dogru\nİlk?,1\n", encoding="utf-8")
    git("init")
    first = registry.kaydet("proje", questions, tmp_path)
    git("add", registry.KAYIT)
    git("commit", "-m", "kayıt")
    assert registry.gonderilmis(tmp_path) == set()  # yerelde kaldı
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    assert registry.ozet(questions) in registry.gonderilmis(tmp_path)

    questions.write_text("soru,dogru\nİlk?,1\nİkinci?,2\n", encoding="utf-8")
    assert registry.ozet(questions) not in registry.gonderilmis(tmp_path)
    second = registry.kaydet("proje", questions, tmp_path)
    assert registry.kaydet("proje", questions, tmp_path) == second != first
    text = (tmp_path / registry.KAYIT).read_text(encoding="utf-8")
    assert text.count(first) == text.count(second) == 1


@pytest.mark.parametrize("path", sorted(registry.DEPO.glob("sinav/s3-*/sorular.csv")), ids=str)
def test_published_exam_questions_match_their_digest_and_carry_no_quotes(path):
    recorded = json.loads((registry.DEPO / registry.KAYIT).read_text(encoding="utf-8"))
    assert registry.ozet(path) == recorded[path.parent.name][-1]
    assert path.read_text(encoding="utf-8").splitlines()[0] == "soru,dogru"
