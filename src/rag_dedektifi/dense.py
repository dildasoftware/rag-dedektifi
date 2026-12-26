"""Anlamsal arama: metinleri sayı dizilerine (vektör) çevirir ve yönü en yakın olanı bulur."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from rag_dedektifi.dataset import Passage

Encoder = Callable[[Sequence[str]], np.ndarray]


@dataclass(frozen=True)
class ModelSpec:
    name: str
    revision: str  # Sabit sürüm: model güncellenirse sonuçlar sessizce değişmez.
    query_prefix: str = ""
    passage_prefix: str = ""
    batch_size: int = 32


MODELS = {
    "minilm": ModelSpec(
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "e8f8c211226b894fcb81acc59f3b34ba3efd5f42",
    ),
    # E5 modelleri bu ön eklerle eğitildi; model kartına göre ön eksiz kullanım sonucu düşürür.
    "e5-small": ModelSpec(
        "intfloat/multilingual-e5-small",
        "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        query_prefix="query: ",
        passage_prefix="passage: ",
    ),
    # Lisans MIT. Bağlı projelerin çoğunun kullandığı model.
    # 8192 token okur; uzun makaleler büyük gruplarla belleği doldurup saatler sürdü.
    "bge-m3": ModelSpec("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181", batch_size=1),
}


def load_encoder(spec: ModelSpec) -> Encoder:
    """Modeli yükler; ilk kullanımda Hugging Face'ten indirir."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise SystemExit("Anlamsal arama için önce: uv sync --extra anlamsal") from error
    model = SentenceTransformer(spec.name, revision=spec.revision, device="cpu")
    return lambda texts: model.encode(
        list(texts), batch_size=spec.batch_size, show_progress_bar=False
    )


def _unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


class DenseSearch:
    def __init__(self, corpus: Mapping[str, Passage], spec: ModelSpec, encode: Encoder) -> None:
        self._spec = spec
        self._encode = encode
        self._ids = list(corpus)
        texts = [f"{spec.passage_prefix}{p.title} {p.text}" for p in corpus.values()]
        self._vectors = _unit(np.asarray(encode(texts), dtype=np.float32))

    def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]:
        """En yakın parçaları (kimlik, kosinüs benzerliği) olarak verir.

        BM25'ten farkı: her sorguya mutlaka sonuç döndürür, ilgisiz bile olsa.
        """
        vector = _unit(np.asarray(self._encode([self._spec.query_prefix + query]), np.float32))[0]
        scores = zip(self._ids, (self._vectors @ vector).tolist(), strict=True)
        return sorted(scores, key=lambda item: (-item[1], item[0]))[:limit]
