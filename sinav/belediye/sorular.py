import sys
from pathlib import Path

sys.path.insert(0, "src")
from ragtr.chunking import make_chunker  # noqa: E402
from ragtr.config import Settings  # noqa: E402
from ragtr.data.dataset import load_corpus, load_qa  # noqa: E402
from ragtr.eval.harness import relevant_chunks  # noqa: E402


def sorular():
    ayar = Settings()
    belgeler = load_corpus(Path("data"))
    parcalar = [p for b in belgeler for p in make_chunker(ayar.chunking, ayar.chunk_words).chunk(b)]
    kimlikle = {b.id: b for b in belgeler}
    for s in load_qa(Path("data")):
        # Her bilgi üç biçimde soruluyor. Yalnızca günlük dille yazılanı alırız: aynı bilgi hem
        # keşfe hem sınava düşmesin. Türkçe harfsiz (ascii) biçim bozuk yazımdır, kullanılmaz.
        if s.variant == "paraphrase":
            yield s.question, sorted(relevant_chunks(s, kimlikle, parcalar))
