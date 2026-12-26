import json
from pathlib import Path


def sorular():
    for s in json.loads(Path("evaluation/questions.json").read_text(encoding="utf-8")):
        yield s["question"], [s["relevant_chunk_id"]]
