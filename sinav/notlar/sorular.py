import json
from pathlib import Path


def sorular():
    for s in json.loads(Path("eval/questions.json").read_text(encoding="utf-8")):
        if s["source"]:
            kaynaklar = s["source"] if isinstance(s["source"], list) else [s["source"]]
            yield s["q"], [Path(k).stem for k in kaynaklar]
    hedefli = json.loads(Path("eval/doc_targeted_v2.json").read_text(encoding="utf-8"))
    for s in hedefli["questions"]:
        yield s["q"], s["docs"]
