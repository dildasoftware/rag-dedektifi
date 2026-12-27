import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "betikler" / "aday_ara.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("aday_ara", SCRIPT)
search = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(search)


def repo(name):
    return {
        "full_name": name,
        "license": None,
        "language": None,
        "pushed_at": "2026-01-02T03:04:05Z",
        "description": "iki\nsatır",
    }


def test_order_is_drawn_by_name_not_by_search_rank():
    names = [f"kisi{i}/depo" for i in range(30)]
    forward = search.birlestir({"a": [repo(n) for n in names]})
    backward = search.birlestir({"a": [repo(n) for n in reversed(names)]})
    assert forward == backward
    assert [r["depo"] for r in forward] != names
    assert [r["sira"] for r in forward] == list(range(1, 31))


def test_same_repository_appears_once_with_all_queries():
    (row,) = search.birlestir({"a": [repo("x/y")], "b": [repo("x/y")]})
    assert row["sorgular"] == "1+2" and row["lisans"] == "" and row["aciklama"] == "iki satır"
