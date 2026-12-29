"""Ajanın deneyebileceği düzeltmeler. Hiçbiri modeli eğitmez; arama öncesini değiştirir."""

import os
import re
from collections import Counter
from collections.abc import Callable, Collection, Mapping
from dataclasses import replace

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import Passage
from rag_dedektifi.evaluation import Retriever
from rag_dedektifi.hybrid import HybridSearch
from rag_dedektifi.text import fold, lower_tr, tokens_prefix

FIXES = {
    "kucuk_harfe_cevir": "sorgu ve dokümanlar aramadan önce küçük harfe çevrilir",
    "ascii_katlama": "sorguda ve dokümanlarda ş→s, ı→i gibi dönüşüm yapılır",
    "yazim_duzeltme": "sorgudaki tanınmayan kelimeler dokümanlardaki en yakın yazıma çevrilir",
    "hibrit": "anlamsal aramaya kelime araması (BM25) eklenir",
}

# Dış bir sistemin dizinine dokunamayız: yalnızca ona giden sorguyu değiştirebiliriz.
QUERY_FIXES = {
    "kucuk_harfe_cevir": "sorgu aramadan önce küçük harfe çevrilir; dokümanlar değişmez",
    "yazim_duzeltme": FIXES["yazim_duzeltme"],
}
# Tek bir yazım hatası için; ajanın deney listesine girmez, yalnızca o açık çıkınca sınanır.
# Son dördü yazım düzeltmeyi de içerir: öyle ölçüldüler (docs/yeni-hatalar.md).
TARGETED_FIXES = {
    "bitisik_ayirma": "sorguda bitişik yazılmış iki kelime, dokümanlardaki kelimelere göre ayrılır",
    "uzayan_kisaltma": "sorguda üç ve daha çok yinelenen ünlü kısaltılır, sonra yazım düzeltilir",
    "ayrik_birlestirme": "sorguda ikiye ayrılmış kelime, birleşiği dokümanlarda geçiyorsa "
    "birleştirilir, sonra yazım düzeltilir",
    "kisa_duzeltme": "yazım düzeltme, üç harfli kelimeleri de tek aday varsa düzeltir",
    "iki_harf_duzeltme": "yazım düzeltme, iki harfi yanlış kelimeyi de tek aday varsa düzeltir",
}
# Harf ikilenmesine yeni düzeltme gerekmedi: bugünkü yazım düzeltme onarıyor (docs/yeni-hatalar.md).
TARGETED_FIX_FOR = dict(
    zip(
        ("bosluk_eksik", "uzayan_harf", "ayri_yazma", "kisa_kelime", "iki_harf"),
        TARGETED_FIXES,
        strict=True,
    )
) | {"harf_ikilenme": "yazim_duzeltme"}

_WORD = re.compile(r"[^\W\d_]+")
_LETTERS = "abcdefghijklmnopqrstuvwxyz"


class SpellingRepair:
    """Dokümanlarda geçmeyen kelimeyi, geçen en yakın yazımla değiştirir.

    Önce yalnızca Türkçe harfleri eksik olanı arar (yanik → yanık), sonra tek harf hatasını
    (ynık → yanık). Sözlük yalnızca dokümanlardan kurulur; sorulara bakmaz.

    `short` üç harfli kelimeye (kza → kaza), `two` iki hataya (bşavruu → başvuru) da bakar.
    İkisi de belirsizse dokunmaz.
    """

    def __init__(self, texts: Collection[str], short: bool = False, two: bool = False) -> None:
        self._short, self._two = short, two
        self._cache: dict[str, str] = {}
        counts = Counter(word for text in texts for word in _WORD.findall(lower_tr(text)))
        self._known = set(counts)
        self._spelling: dict[str, str] = {}
        self._frequency = Counter()
        for word, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
            self._spelling.setdefault(fold(word), word)
            self._frequency[fold(word)] += count

    def _repair_word(self, match: re.Match[str]) -> str:
        word = match.group()
        if lower_tr(word) in self._known:
            return word
        plain = fold(word)
        if plain in self._spelling:
            return self._spelling[plain]
        if self._short and len(plain) == 3 and plain not in _FOLDED_SMALL:
            options = _missing_or_swapped(plain) & self._spelling.keys()
            return self._spelling[options.pop()] if len(options) == 1 else word
        if len(plain) < 4:
            return word
        near = _one_edit_away(plain) & self._spelling.keys()
        if not near:
            return self._two_edits(word, plain) if self._two and len(plain) >= 5 else word

        def order(candidate: str) -> tuple[int, int, str]:
            # Türkçede ekler sonda: ortak başlangıcı uzun olan, aynı kökten gelme olasılığı
            # yüksek olandır (yaniga için "yanına" değil "yanığı").
            shared = len(os.path.commonprefix([candidate, plain]))
            return (-shared, -self._frequency[candidate], candidate)

        return self._spelling[min(near, key=order)]

    def _two_edits(self, word: str, plain: str) -> str:
        """İki adım uzaktaki adaylar yalnızca ekleriyle ayrılıyorsa (ilk 5 harf) en sık geçeni."""
        if word not in self._cache:  # büyük sözlükte tek kelime için binlerce aday var
            options = [
                known
                for known in self._spelling
                if known[0] == plain[0]
                and abs(len(known) - len(plain)) <= 2
                and _distance(known, plain) == 2
            ]
            if len({option[:5] for option in options}) == 1:
                best = min(options, key=lambda option: (-self._frequency[option], option))
                self._cache[word] = self._spelling[best]
            else:
                self._cache[word] = word
        return self._cache[word]

    def __call__(self, text: str) -> str:
        return _WORD.sub(self._repair_word, text)


# Sorularda bitişik yazılabilen, belgelerde ise geçmeyebilen kısa kelimeler.
_SMALL_WORDS = frozenset(
    "mi mı mu mü ne kaç kim nasıl neden nerede hangi hangisi bu şu bir ve de da ki için ile en çok "
    "var yok".split()
)
_FOLDED_SMALL = frozenset(fold(word) for word in _SMALL_WORDS)


class StretchedLetters:
    """Üç ve daha çok yinelenen ünlüyü kısaltır; ikilisi belgelerde geçiyorsa ikiye (saaat → saat).

    Belgelerde geçen kelimeye ve Roma rakamına (III, VIII) dokunmaz.
    """

    _RUN = re.compile(r"([aeıioöuüAEIİOÖUÜ])\1{2,}")

    def __init__(self, texts: Collection[str]) -> None:
        self._known = {fold(word) for text in texts for word in _WORD.findall(text)}

    def _shorten(self, match: re.Match[str]) -> str:
        word = match.group()
        if fold(word) in self._known or re.fullmatch("[IVXLCDM]+", word):
            return word
        double = self._RUN.sub(r"\1\1", word)
        return double if fold(double) in self._known else self._RUN.sub(r"\1", word)

    def __call__(self, text: str) -> str:
        return _WORD.sub(self._shorten, text)


class WordJoiner:
    """İkiye ayrılmış kelimeyi birleştirir: her kes → herkes.

    Yalnızca birleşiği dokümanlarda geçiyor ve parçalardan en az biri tanınmıyorsa. "bir çok"
    gibi iki yarısı da kelime olan yazıma dokunmaz.
    """

    def __init__(self, texts: Collection[str]) -> None:
        self._known = {fold(word) for text in texts for word in _WORD.findall(text)}

    def _is_word(self, part: str) -> bool:
        return fold(part) in self._known or fold(part) in _FOLDED_SMALL

    def __call__(self, text: str) -> str:
        parts, i = re.split(r"([^\W\d_]+)", text), 1
        while i + 2 < len(parts):
            first, gap, second = parts[i : i + 3]
            if (
                gap == " "
                and fold(first + second) in self._known
                and not (self._is_word(first) and self._is_word(second))
            ):
                parts[i : i + 3] = [first + second]
            else:
                i += 2
        return "".join(parts)


class WordSplitter:
    """Bitişik yazılmış iki kelimeyi ayırır: hangişehirde → hangi şehirde.

    Yalnızca dokümanlarda geçmeyen kelimeye bakar ve ancak iki yarısı da tanınıyorsa ayırır. Birden
    çok yer uygunsa, dokümanlarda az geçen yarısı en sık olan seçilir.
    """

    def __init__(self, texts: Collection[str]) -> None:
        self._counts = Counter(
            fold(word) for text in texts for word in _WORD.findall(lower_tr(text))
        )
        self._small = {fold(word) for word in _SMALL_WORDS}

    def _weight(self, part: str) -> int:
        """0: tanınmıyor. Kısa parçalar rastlantıyla eşleşmesin diye en az üç harf istenir."""
        if part in self._small:
            return max(1, self._counts[part])
        return self._counts[part] if len(part) >= 3 else 0

    def _split(self, match: re.Match[str]) -> str:
        word = match.group()
        plain = fold(word)
        if plain in self._counts or plain in self._small or len(plain) != len(word):
            return word
        weights = {
            i: min(self._weight(plain[:i]), self._weight(plain[i:]))
            for i in range(2, len(plain) - 1)
        }
        best = max(weights, key=lambda i: (weights[i], i), default=0)
        return f"{word[:best]} {word[best:]}" if best and weights[best] else word

    def __call__(self, text: str) -> str:
        return _WORD.sub(self._split, text)


def _one_edit_away(word: str) -> set[str]:
    splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
    deletes = {a + b[1:] for a, b in splits if b}
    swaps = {a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1}
    replaces = {a + c + b[1:] for a, b in splits if b for c in _LETTERS}
    inserts = {a + c + b for a, b in splits for c in _LETTERS}
    return deletes | swaps | replaces | inserts


def _missing_or_swapped(word: str) -> set[str]:
    """Bir harfi eksik ya da iki komşu harfi yer değiştirmiş kelimenin asılları; ilk harf sabit."""
    missing = {word[:i] + c + word[i:] for i in range(1, len(word) + 1) for c in _LETTERS}
    swapped = {word[:i] + word[i + 1] + word[i] + word[i + 2 :] for i in range(1, len(word) - 1)}
    return missing | swapped


def _distance(a: str, b: str) -> int:
    """Ekleme, silme, değiştirme ve komşu harflerin yer değiştirmesi birer adım sayılır."""
    before_last: list[int] = []
    last = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            best = min(last[j] + 1, row[-1] + 1, last[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                best = min(best, before_last[j - 2] + 1)
            row.append(best)
        before_last, last = last, row
    return last[-1]


class _Prepared:
    """Sorguyu bir dizi adımdan geçirip asıl aramaya verir."""

    def __init__(self, engine: Retriever, steps: list[Callable[[str], str]]) -> None:
        self._engine = engine
        self._steps = steps

    def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]:
        for step in self._steps:
            query = step(query)
        return self._engine.search(query, limit)


def plan(fixes: Collection[str]) -> list[tuple[type | None, dict[str, bool]]]:
    """Sorgunun geçeceği adımlar, sırayla: (sınıf, seçenekler). None: küçük harfe çevirme.

    Ölçüm de kullanıcıya verilen hazır kod da adımları buradan alır.
    """
    if unknown := set(fixes) - QUERY_FIXES.keys() - TARGETED_FIXES.keys():
        raise ValueError(f"sorgu tarafında yapılamayan düzeltme: {', '.join(sorted(unknown))}")
    steps: list[tuple[type | None, dict[str, bool]]] = []
    if "uzayan_kisaltma" in fixes:
        steps.append((StretchedLetters, {}))
    if "ayrik_birlestirme" in fixes:
        steps.append((WordJoiner, {}))
    if "bitisik_ayirma" in fixes:
        steps.append((WordSplitter, {}))
    if set(fixes) - {"bitisik_ayirma", "kucuk_harfe_cevir"}:
        options = {"short": "kisa_duzeltme" in fixes, "two": "iki_harf_duzeltme" in fixes}
        steps.append((SpellingRepair, options))
    if "kucuk_harfe_cevir" in fixes:
        steps.append((None, {}))
    return steps


def with_query_fixes(
    corpus: Mapping[str, Passage], engine: Retriever, fixes: Collection[str]
) -> Retriever:
    """Hazır bir aramaya, yalnızca sorguyu değiştiren düzeltmeleri ekler."""
    texts = [f"{p.title} {p.text}" for p in corpus.values()]
    steps = [lower_tr if kind is None else kind(texts, **options) for kind, options in plan(fixes)]
    return _Prepared(engine, steps)


def with_fixes(
    corpus: Mapping[str, Passage],
    build: Callable[[Mapping[str, Passage]], Retriever],
    fixes: Collection[str],
) -> Retriever:
    """`build` ile kurulan aramanın, seçilen düzeltmeler uygulanmış halini verir."""
    if unknown := set(fixes) - FIXES.keys():
        raise ValueError(f"bilinmeyen düzeltme: {', '.join(sorted(unknown))}")
    both_sides: list[Callable[[str], str]] = []
    if "kucuk_harfe_cevir" in fixes:
        both_sides.append(lower_tr)
    if "ascii_katlama" in fixes:
        both_sides.append(lambda text: fold(text, keep_case=True))
    prepared = dict(corpus)
    for step in both_sides:
        prepared = {
            i: replace(p, title=step(p.title), text=step(p.text)) for i, p in prepared.items()
        }
    engine: Retriever = _Prepared(build(prepared), both_sides)
    if "hibrit" in fixes:
        engine = HybridSearch(engine, BM25(corpus, tokens_prefix))
    if "yazim_duzeltme" in fixes:
        repair = SpellingRepair([f"{p.title} {p.text}" for p in corpus.values()])
        engine = _Prepared(engine, [repair])
    return engine
