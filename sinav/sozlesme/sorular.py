import json
from pathlib import Path


def sorular():
    for satir in Path("eval/questions.jsonl").read_text(encoding="utf-8").split("\n"):
        if not satir.strip():
            continue
        s = json.loads(satir)
        # KVKK bağlı bir projede de var: cevabı orada olan sorular sınava girmez.
        if s["gold"] and not any(madde.startswith("kvkk") for madde in s["gold"]):
            yield s["question"], s["gold"]
