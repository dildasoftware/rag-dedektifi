import importlib.util
from pathlib import Path

import pytest

from rag_dedektifi.questions import style_of

SCRIPT = Path(__file__).parents[1] / "betikler" / "soru_grubu.py"
if not SCRIPT.exists():
    pytest.skip("betikler/ yalnızca depoda var", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("soru_grubu", SCRIPT)
batch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(batch)

TEXT = "Abonelik ücretleri her ayın ilk haftasında banka hesabından otomatik olarak çekilir."
KEYS = [key for key in map(str, range(40)) if style_of(key) == "terim"][:3]
PASSAGES = {key: f"{TEXT} Kural {key} geçerlidir." for key in KEYS}
GOOD = ["Abonelik param hangi gün çekilir?", "Ücret neden kesildi, banka bilir mi?"]


def row(key, question):
    return {"parca": key, "soru": question, "kanit": f"Kural {key} geçerlidir"}


def test_batch_keeps_draft_order_and_skips_empty_rows():
    draft = [row(KEYS[0], GOOD[0]), row(KEYS[1], ""), row(KEYS[2], GOOD[1])]
    assert batch.grup(draft, PASSAGES, 2) == [(GOOD[0], KEYS[0]), (GOOD[1], KEYS[2])]


@pytest.mark.parametrize(
    ("questions", "previous", "message"),
    [
        ([GOOD[0], "Müşteri temsilcisine nasıl ulaşırım?"], [], "Kurala uymayan"),
        ([GOOD[0], GOOD[0]], [], "aynı soru"),
        ([GOOD[0]], [], "Taslakta 1 soru"),
        (GOOD, [("Eski soru?", KEYS[0])], "değişmiş"),
    ],
)
def test_batch_refuses_rule_breaks_shortage_and_changed_questions(questions, previous, message):
    draft = [row(key, question) for key, question in zip(KEYS, questions, strict=False)]
    with pytest.raises(SystemExit, match=message):
        batch.grup(draft, PASSAGES, 2, previous)


def test_batch_refuses_evidence_shared_by_overlapping_passages():
    draft = [{**row(KEYS[0], GOOD[0]), "kanit": "otomatik  olarak çekilir"}]
    with pytest.raises(SystemExit, match="komşu parçada"):
        batch.grup(draft, PASSAGES, 1)
