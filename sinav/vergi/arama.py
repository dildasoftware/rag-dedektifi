from rag.config import get_settings
from rag.embeddings import get_embedder
from rag.index import VectorIndex
from rag.search import Searcher

ayar = get_settings()
dizin = VectorIndex.load(ayar.index_dir, get_embedder(ayar.embed_backend, ayar.embed_model))
arama = Searcher(dizin)


def parcalar():
    return {c.id: c.text for c in dizin.chunks}


def ara(soru, limit):
    return [(c.id, puan) for c, puan in arama.search(soru, k=limit, mode=ayar.search_mode)]
