"""Metni arama terimlerine çevirir."""

import re
import unicodedata

_TURKISH_LOWER = str.maketrans({"I": "ı", "İ": "i"})
_ASCII = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")
_WORD = re.compile(r"\w+")


def lower_tr(text: str) -> str:
    """Türkçe küçük harf. Python'un lower() işlevi I'yı i, İ'yi iki karakter yapar."""
    return unicodedata.normalize("NFC", text).translate(_TURKISH_LOWER).lower()


def fold(text: str, keep_case: bool = False) -> str:
    """Türkçe harfleri ASCII karşılığına çevirir; istenmedikçe küçük harf de yapar."""
    if keep_case:
        return unicodedata.normalize("NFC", text).translate(_ASCII)
    return lower_tr(text).translate(_ASCII)


def tokens_plain(text: str) -> list[str]:
    """Python'un kendi lower() işlevi. Yalnızca karşılaştırma için."""
    return _WORD.findall(text.lower())


def tokens_turkish(text: str) -> list[str]:
    return _WORD.findall(lower_tr(text))


def tokens_folded(text: str) -> list[str]:
    """Türkçe küçük harf ve ASCII katlama: 'KIRIĞI', 'kırığı' ve 'kirigi' aynı terim olur."""
    return _WORD.findall(fold(text))


def tokens_prefix(text: str) -> list[str]:
    """Katlama ve her kelimenin ilk 5 harfi: ekler sonda olduğu için çoğu ek düşer."""
    return [token[:5] for token in tokens_folded(text)]


ANALYZERS = {
    "basit": tokens_plain,
    "turkce": tokens_turkish,
    "katlama": tokens_folded,
    "ilk5": tokens_prefix,
}
