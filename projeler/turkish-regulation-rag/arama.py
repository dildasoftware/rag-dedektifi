import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402
from retrieve import Retriever  # noqa: E402  (projenin kendi araması)

# Model adları projenin final_config.json dosyasındaki dondurulmuş ayardır.
arama = Retriever(sys.argv[1], dense="bge-m3", reranker="mmarco-mMiniLMv2")
calistir(lambda soru, limit: [(satir["id"], puan) for satir, puan in arama.search(soru, limit)])
