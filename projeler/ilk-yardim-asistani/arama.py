import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

sys.path.insert(0, str(Path.cwd() / "src"))
from db import get_connection  # noqa: E402  (asistanın kendi modülleri)
from ingest import ingest_all  # noqa: E402
from retrieval import bm25_search_with_fallback  # noqa: E402

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as klasor:
    veritabani = str(Path(klasor) / "afet.db")
    ingest_all(db_path=veritabani)
    baglanti = get_connection(veritabani)

    def ara(soru, limit):
        # Adım metni "6. Yanık bölgeyi..." diye başlar: kimlik belge adı ve adım numarasıdır.
        return [
            (f"{Path(s['source_doc']).stem}#{s['content'].split('.')[0]}", -s["score"])
            for s in bm25_search_with_fallback(baglanti, soru, k=limit)
        ]

    calistir(ara)
    baglanti.close()
