import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

sys.path.insert(0, str(Path.cwd() / "src"))
from turkish_rag_eval.chunking import STRATEGIES  # noqa: E402  (projenin kendi modülleri)
from turkish_rag_eval.models import DEFAULT_MODEL  # noqa: E402
from turkish_rag_eval.serve import build  # noqa: E402

makaleler = json.loads(Path("data/raw/corpus.json").read_text(encoding="utf-8"))
parcalar = [p for makale in makaleler for p in STRATEGIES["hierarchical"](makale)]
_, arama = build(parcalar, DEFAULT_MODEL if sys.argv[1] == "hibrit" else None)


def ara(soru, limit):
    # Bir makalenin birden çok parçası gelebilir; ilk (en iyi) parça makalenin sırasını belirler.
    sirali = {}
    for n, puan in arama.search(soru, len(parcalar)):
        if puan > 0:  # hiç ortak kelimesi olmayan parça bulunmuş sayılmaz
            sirali.setdefault(parcalar[n]["doc_id"], puan)
    return list(sirali.items())[:limit]


calistir(ara)
