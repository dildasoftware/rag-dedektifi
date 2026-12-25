import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

# kopru projenin klasörünü yola ekler; aşağıdakilerden önce yüklenmeli.
# isort: split
from app.config import Settings  # noqa: E402  (projenin kendi modülleri)
from app.services.knowledge_base import KnowledgeBase  # noqa: E402
from app.services.retrieval.keyword_retriever import KeywordRetriever  # noqa: E402

ayar = Settings(_env_file=None)
arama = KeywordRetriever(
    KnowledgeBase(Path("data/knowledge_base.json")),
    min_match_score=ayar.min_match_score,
    tenant_id=ayar.tenant_id,
    locale=ayar.locale,
)
calistir(lambda soru, limit: [(s.entry.id, s.score) for s in arama.retrieve(soru, top_k=limit)])
