from kap_analyst.evaluation import relevance_sets
from kap_analyst.ingest import load_manifest
from kap_analyst.labels import load_qa


def sorular():
    # Doğru sayfa kuralı projenindir: aynı rakamın basıldığı öteki sayfalar da doğru sayılır.
    etiketler = [s for s in load_qa() if s.lang == "tr"]
    dogrular = relevance_sets(etiketler, load_manifest())
    for s in etiketler:
        yield s.question, [f"{belge}#{sayfa}" for belge, sayfa in sorted(dogrular[s.id])]
