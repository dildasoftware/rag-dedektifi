import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as klasor:
    # Ayarlar içe aktarılırken okunur: önce ortam hazırlanır.
    os.environ.update(
        RAG_DB_PATH=str(Path(klasor) / "rag.sqlite3"), RAG_PROVIDER="fallback", RAG_WEB="0"
    )
    from rag.config import settings  # projenin kendi modülleri
    from rag.database import RagDatabase
    from rag.ingest import ingest
    from rag.providers import make_provider
    from rag.retrieval import Retriever

    ingest(reset=True)
    veritabani = RagDatabase(settings.db_path)
    arama = Retriever(veritabani, make_provider())

    def ara(soru, limit):
        # Bir belgenin birden çok parçası gelebilir; ilk (en iyi) parça belgenin sırasını belirler.
        belgeler = {}
        for parca in arama.retrieve(soru, top_k=len(arama.items)):
            belgeler.setdefault(parca.source, parca.score)
        return list(belgeler.items())[:limit]

    calistir(ara)
    veritabani.close()
