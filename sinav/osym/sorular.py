from pathlib import Path

import yaml


def sorular():
    veri = yaml.safe_load(Path("data/eval/questions.yaml").read_text(encoding="utf-8"))
    for s in veri["questions"]:
        # Önceki sorulara bağlı olanlar (multi_turn) tek başına anlamlı değil.
        if s["answerable"] and not s.get("history"):
            yield s["question"], [f"{g['file']}#{g['page']}" for g in s["gold_sources"]]
