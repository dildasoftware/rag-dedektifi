import json
from pathlib import Path


def sorular():
    for satir in Path("data/eval/qa.jsonl").read_text(encoding="utf-8").split("\n"):
        if satir.strip() and (s := json.loads(satir))["lang"] == "tr":
            yield s["question"], [f"{s['doc_id']}#{sayfa}" for sayfa in s["gold_pages"]]
