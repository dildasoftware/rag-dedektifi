"""Bir sorudan, gerçek kullanıcıların yapabileceği yazım bozulmalarını üretir.

Komutlar, adresler, sürüm numaraları ve rakam içeren kelimeler korunur. Aynı seed her
bilgisayarda aynı varyasyonları verir.
"""

import random
import re
from collections.abc import Callable, Collection
from dataclasses import dataclass
from difflib import SequenceMatcher

from rag_dedektifi.dataset import Dataset, Query
from rag_dedektifi.text import lower_tr

_PROTECTED = re.compile(
    r"""
    `[^`]*`                      # kod parçası
    | https?://\S+               # adres
    | [A-Za-z]:\\\S+             # Windows dosya yolu
    | (?<!\S)[~.]?/\S+           # Linux dosya yolu
    | (?<!\S)--?[A-Za-z][\w-]*   # komut seçeneği
    | \w+(?:[._/\\-]\w+)+        # 3.11, dosya.txt, bak-dinle
    | \w*\d\w*                   # rakam içeren kelime
    """,
    re.VERBOSE,
)
_WORD = re.compile(r"[^\W\d_]+")
_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
_UPPER = str.maketrans({"i": "İ", "ı": "I"})

# Türkçe Q klavye: her satır bir öncekine göre biraz sağa kayıktır.
_KEY_ROWS = (("qwertyuıopğü", 0.0), ("asdfghjklşi", 0.25), ("zxcvbnmöç", 0.75))
_KEYS = {
    letter: (column + shift, row)
    for row, (letters, shift) in enumerate(_KEY_ROWS)
    for column, letter in enumerate(letters)
}
NEIGHBOURS = {
    a: "".join(
        b for b, (bx, by) in _KEYS.items() if a != b and (ax - bx) ** 2 + (ay - by) ** 2 <= 1.6
    )
    for a, (ax, ay) in _KEYS.items()
}

_COLLOQUIAL = (
    (re.compile(r"\bne (?=yap)"), "n"),  # ne yapmalıyım → napmalıyım
    (re.compile(r"\bnyap"), "nap"),
    (re.compile(r"\bbir şey"), "bişey"),
    (re.compile(r"\bnasıl\b"), "nası"),
    (re.compile(r"(?<=[ıiuü])yorum\b"), "yom"),  # yapıyorum → yapıyom
    (re.compile(r"(?<=[ıiuü])yorsun\b"), "yosun"),
    (re.compile(r"(?<=[ıiuü])yor\b"), "yo"),
    (re.compile(r"acağım\b"), "ıcam"),  # yapacağım → yapıcam
    (re.compile(r"eceğim\b"), "icem"),
    (re.compile(r" (?=m[ıiuü](?:y[ıiuü]m|s[ıiuü]n)?\b)"), ""),  # sürülür mü → sürülürmü
)

_VOWEL, _CONSONANT = "aeıioöuü", "bcçdfgğhjklmnprsştvyz"
_CLOSE_VOWEL = dict(zip(_VOWEL, "ıiıiuüuü", strict=True))
_SPOKEN = (
    (re.compile(f"(?<=[{_VOWEL}])ğ(?=[{_VOWEL}])"), ""),  # değer → deer
    (re.compile(rf"(?<=[{_VOWEL}])([{_CONSONANT}])\1"), r"\1"),  # dikkat → dikat
    # Çift ünsüzle başlayan alıntı kelimeye ünlü eklenir: program → purogram, tren → tiren
    (
        re.compile(rf"^([{_CONSONANT}])(?=[rl]([{_VOWEL}]))", re.IGNORECASE),
        lambda match: match[1] + _CLOSE_VOWEL[lower_tr(match[2])],
    ),
)

Transform = Callable[[str, random.Random], str]


@dataclass(frozen=True)
class Variation:
    query_id: str
    category: str
    text: str
    seed: int
    status: str  # "kural": anlam yazım kuralıyla korunur, "inceleme": insan bakmalı
    changes: tuple[tuple[int, str, str], ...]  # (sorudaki konum, eski, yeni)


def _outside_protected(text: str, change: Callable[[str], str]) -> str:
    parts, end = [], 0
    for match in _PROTECTED.finditer(text):
        parts += [change(text[end : match.start()]), match.group()]
        end = match.end()
    return "".join([*parts, change(text[end:])])


def _editable_words(text: str, minimum: int) -> list[re.Match[str]]:
    blocked = [match.span() for match in _PROTECTED.finditer(text)]
    return [
        word
        for word in _WORD.finditer(text)
        if len(word.group()) >= minimum
        and not any(start < word.end() and word.start() < end for start, end in blocked)
    ]


def _edit_one_word(text: str, rng: random.Random, edit: Callable[[str], str]) -> str:
    words = _editable_words(text, minimum=4)
    if not words:
        return text
    word = rng.choice(words)
    return text[: word.start()] + edit(word.group()) + text[word.end() :]


def ascii_full(text: str, rng: random.Random) -> str:
    return _outside_protected(text, lambda part: part.translate(_ASCII))


def ascii_partial(text: str, rng: random.Random) -> str:
    """Türkçe harflerin yaklaşık yarısını ASCII yapar."""

    def change(part: str) -> str:
        return "".join(
            letter.translate(_ASCII)
            if letter != letter.translate(_ASCII) and rng.random() < 0.5
            else letter
            for letter in part
        )

    return _outside_protected(text, change)


def _edit_word_of(
    text: str, rng: random.Random, suits: Callable[[str], bool], edit: Callable[[str], str]
) -> str:
    words = [word for word in _editable_words(text, minimum=3) if suits(word.group())]
    if not words:
        return text
    word = rng.choice(words)
    return text[: word.start()] + edit(word.group()) + text[word.end() :]


def _slip(word: str, rng: random.Random) -> str:
    """İlk harfe dokunmadan bir harfi siler ya da iki komşu harfin yerini değiştirir."""
    if len(word) > 3 and rng.random() < 0.5:
        i = rng.randrange(1, len(word))
        return word[:i] + word[i + 1 :]
    i = rng.randrange(1, len(word) - 1)
    return word[:i] + word[i + 1] + word[i] + word[i + 2 :]


def stretched(text: str, rng: random.Random) -> str:
    """Bir ünlüyü uzatır: çok → çoook."""

    def edit(word: str) -> str:
        i = rng.choice([i for i, letter in enumerate(word) if lower_tr(letter) in _VOWEL])
        return word[:i] + word[i] * rng.choice((3, 4, 5)) + word[i + 1 :]

    return _edit_word_of(text, rng, lambda w: any(h in _VOWEL for h in lower_tr(w)), edit)


def doubled(text: str, rng: random.Random) -> str:
    """Bir harfi bir kez daha yazar: yanık → yannık. Yanındaki harf aynıysa o yer seçilmez.

    Ölçümdeki tanımın aynısı (betikler/harf_ikilenme.py); üçlü ünlü çıkmaz, o `uzayan_harf`.
    """

    def edit(word: str) -> str:
        places = [
            i
            for i in range(1, len(word))
            if word[i] != word[i - 1] and (i + 1 == len(word) or word[i] != word[i + 1])
        ]
        if not places:
            return word
        i = rng.choice(places)
        return word[: i + 1] + word[i] + word[i + 1 :]

    return _edit_one_word(text, rng, edit)


def split_word(text: str, rng: random.Random) -> str:
    """Kelimenin ortasına boşluk koyar: herkes → her kes."""

    def edit(word: str) -> str:
        i = rng.randrange(2, len(word) - 1)
        return f"{word[:i]} {word[i:]}"

    return _edit_word_of(text, rng, lambda w: len(w) >= 5, edit)


def short_word_slip(text: str, rng: random.Random) -> str:
    return _edit_word_of(text, rng, lambda w: len(w) in (3, 4), lambda w: _slip(w, rng))


def two_slips(text: str, rng: random.Random) -> str:
    return _edit_word_of(text, rng, lambda w: len(w) >= 6, lambda w: _slip(_slip(w, rng), rng))


def upper(text: str, rng: random.Random) -> str:
    return _outside_protected(text, lambda part: part.translate(_UPPER).upper())


def lower(text: str, rng: random.Random) -> str:
    return _outside_protected(text, lower_tr)


def deletion(text: str, rng: random.Random) -> str:
    def edit(word: str) -> str:
        i = rng.randrange(1, len(word))
        return word[:i] + word[i + 1 :]

    return _edit_one_word(text, rng, edit)


def transposition(text: str, rng: random.Random) -> str:
    def edit(word: str) -> str:
        i = rng.randrange(1, len(word) - 1)
        return word[:i] + word[i + 1] + word[i] + word[i + 2 :]

    return _edit_one_word(text, rng, edit)


def neighbour_key(text: str, rng: random.Random) -> str:
    def edit(word: str) -> str:
        i = rng.randrange(1, len(word))
        near = NEIGHBOURS.get(lower_tr(word[i]))
        return word[:i] + rng.choice(near) + word[i + 1 :] if near else word

    return _edit_one_word(text, rng, edit)


def as_spoken(text: str, rng: random.Random) -> str:
    """Bir kelimeyi okunduğu gibi yazar; hiçbir kurala uyan kelime yoksa metin değişmez."""
    options = [
        text[: word.start()] + pattern.sub(new, word.group(), count=1) + text[word.end() :]
        for word in _editable_words(text, minimum=4)
        for pattern, new in _SPOKEN
        if pattern.search(word.group())
    ]
    return rng.choice(options) if options else text


def no_punctuation(text: str, rng: random.Random) -> str:
    return _outside_protected(text, lambda part: re.sub(r"[^\w\s]", "", part)).strip()


def missing_space(text: str, rng: random.Random) -> str:
    """Yan yana iki kelimeyi bitişik yazar."""
    words = _editable_words(text, minimum=1)
    gaps = [
        a.end() for a, b in zip(words, words[1:], strict=False) if text[a.end() : b.start()] == " "
    ]
    if not gaps:
        return text
    gap = rng.choice(gaps)
    return text[:gap] + text[gap + 1 :]


def colloquial(text: str, rng: random.Random) -> str:
    def change(part: str) -> str:
        for pattern, replacement in _COLLOQUIAL:
            part = pattern.sub(replacement, part)
        return part

    return _outside_protected(text, change)


def mobile(text: str, rng: random.Random) -> str:
    """Telefonda hızlı yazım: gündelik dil, bir harf hatası, ASCII, noktalamasız, küçük harf."""
    text = no_punctuation(neighbour_key(colloquial(text, rng), rng), rng)
    return _outside_protected(ascii_full(text, rng), str.lower)


# Sıra önemli: aynı metin iki kategoride çıkarsa ilk kategoriye yazılır.
# (dönüşüm, rastgele mi, bir kelimeyi başka bir kelimeye çevirebilir mi)
CATEGORIES: dict[str, tuple[Transform, bool, bool]] = {
    "ascii": (ascii_full, False, False),
    "kismi_ascii": (ascii_partial, True, False),
    "buyuk_harf": (upper, False, False),
    "harf_eksik": (deletion, True, True),
    "harf_yer_degistirme": (transposition, True, True),
    "komsu_tus": (neighbour_key, True, True),
    "noktalamasiz": (no_punctuation, False, False),
    "gundelik": (colloquial, False, False),
    "bosluk_eksik": (missing_space, True, False),
    "mobil": (mobile, True, True),
}


# Kontrollü deneylerde birleştirilebilen bozulmalar, uygulanma sırasıyla. Harf hataları önce
# gelir: aynı seed'de "komsu_tus" tek başına da "ascii" ile birlikte de aynı harfi bozar,
# böylece iki deney arasındaki fark yalnızca eklenen bozulmadan kaynaklanır.
COMPONENTS: dict[str, tuple[Transform, str]] = {
    "harf_eksik": (deletion, "bir kelimede bir harf unutulur"),
    "harf_yer_degistirme": (transposition, "bir kelimede yan yana iki harf yer değiştirir"),
    "komsu_tus": (neighbour_key, "bir harf yerine klavyedeki komşusuna basılır"),
    "okundugu_gibi": (as_spoken, "kelime okunduğu gibi yazılır: deer, dikat, purogram"),
    "bosluk_eksik": (missing_space, "iki kelime bitişik yazılır"),
    "gundelik": (colloquial, "napılır, yapıyom, sürülürmü gibi gündelik yazım"),
    "noktalamasiz": (no_punctuation, "noktalama işaretleri yazılmaz"),
    "buyuk_harf": (upper, "bütün harfler BÜYÜK yazılır"),
    "kucuk_harf": (lower, "bütün harfler küçük yazılır"),
    "kismi_ascii": (ascii_partial, "Türkçe harflerin yaklaşık yarısı ASCII yazılır"),
    "ascii": (ascii_full, "Türkçe harfler hiç kullanılmaz: ş→s, ı→i, ğ→g"),
}
# Yalnızca `inspect` dener, araştırma bittikten sonra ve tek başına. Ajan, yöntem yarışları ve
# sınavlar COMPONENTS ile yapıldı; oraya eklemek onların sonuçlarını değiştirirdi.
EXTRA_COMPONENTS: dict[str, tuple[Transform, str]] = {
    "uzayan_harf": (stretched, "bir harf uzatılır: çoook"),
    "ayri_yazma": (split_word, "bir kelime yanlışlıkla ikiye ayrılır: her kes"),
    "kisa_kelime": (short_word_slip, "3-4 harfli bir kelimede harf hatası yapılır: kza"),
    "iki_harf": (two_slips, "bir kelimede iki harf hatası birden yapılır: bşavruu"),
    "harf_ikilenme": (doubled, "bir harf iki kez yazılır: yannık"),
}
ALL_COMPONENTS = COMPONENTS | EXTRA_COMPONENTS
# Başka bir kelime oluşturabilen, bu yüzden bilinen kelimelerle karşılaştırılan bozulmalar.
_MAY_CHANGE_WORD = {
    *("harf_eksik", "harf_yer_degistirme", "komsu_tus", "okundugu_gibi"),
    *("kisa_kelime", "iki_harf", "harf_ikilenme"),
}
CONFLICTS = ({"buyuk_harf", "kucuk_harf"}, {"ascii", "kismi_ascii"})


def _changes(old: str, new: str) -> tuple[tuple[int, str, str], ...]:
    codes = SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    return tuple((i, old[i:j], new[a:b]) for tag, i, j, a, b in codes if tag != "equal")


def _plain_words(text: str) -> set[str]:
    return set(_WORD.findall(lower_tr(text).translate(_ASCII)))


def known_words(dataset: Dataset) -> set[str]:
    """Doküman ve sorularda geçen kelimeler, ASCII'ye katlanmış olarak."""
    texts = [f"{p.title} {p.text}" for p in dataset.corpus.values()]
    texts += [query.text for query in dataset.queries.values()]
    return set().union(*(_plain_words(text) for text in texts))


def combine(
    query: Query, components: Collection[str], vocabulary: Collection[str], seed: int
) -> str:
    """Seçilen bozulmaları tek soruda birleştirir.

    Bir harf hatası başka bir bilinen kelime oluşturursa yeni bir hata çekilir; 20 denemede
    güvenli hata bulunamazsa o bozulma atlanır.
    """
    if unknown := set(components) - ALL_COMPONENTS.keys():
        raise ValueError(f"bilinmeyen bozulma: {', '.join(sorted(unknown))}")
    for conflict in CONFLICTS:
        if conflict <= set(components):
            raise ValueError(f"birlikte kullanılamaz: {', '.join(sorted(conflict))}")
    text = query.text
    for name, (transform, _) in ALL_COMPONENTS.items():
        if name not in components:
            continue
        for attempt in range(20):
            rng = random.Random(f"{seed}:{query.id}:{name}:{attempt}")
            changed = transform(text, rng)
            new_words = _plain_words(changed) - _plain_words(text)
            if name not in _MAY_CHANGE_WORD or new_words.isdisjoint(vocabulary):
                text = changed
                break
    return text


def make_variations(
    query: Query, vocabulary: Collection[str], seed: int, per_category: int = 3
) -> list[Variation]:
    """Her kategoriden en çok `per_category` farklı varyasyon üretir.

    `vocabulary`, ASCII'ye katlanmış bilinen kelimelerdir. Harf hatası yeni bir bilinen kelime
    oluşturduysa anlam değişmiş olabilir; varyasyon "inceleme" durumuna alınır.
    """
    seen, result = {query.text}, []
    for category, (transform, is_random, may_change_word) in CATEGORIES.items():
        rng = random.Random(f"{seed}:{query.id}:{category}")
        found = 0
        for _ in range(per_category * 5 if is_random else 1):
            text = transform(query.text, rng)
            if text in seen or found == per_category:
                continue
            seen.add(text)
            found += 1
            new_words = _plain_words(text) - _plain_words(query.text)
            risky = may_change_word and not new_words.isdisjoint(vocabulary)
            status = "inceleme" if risky else "kural"
            result.append(
                Variation(query.id, category, text, seed, status, _changes(query.text, text))
            )
    return result
