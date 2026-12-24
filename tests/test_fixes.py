import random

import pytest

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import Query
from rag_dedektifi.fixes import SpellingRepair, with_fixes
from rag_dedektifi.text import fold
from rag_dedektifi.variations import COMPONENTS, combine, neighbour_key

REPAIR = SpellingRepair(["Yanık bölgeyi soğutun", "yanığı yanına turnike", "yanına kol"])


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("yanik bolgeyi", "yanık bölgeyi"),  # yalnızca Türkçe harfler eksik
        ("turnkie", "turnike"),  # yer değiştirme
        ("trnike", "turnike"),  # eksik harf
        ("tutnike", "turnike"),  # yanlış harf
        ("YANIK", "YANIK"),  # tanınan kelimenin yazımına dokunulmaz
        ("kpl", "kpl"),  # kısa kelimede tahmin yapılmaz
        ("bilgisayar", "bilgisayar"),  # yakını yok
        ("yaniga", "yanığı"),  # daha sık geçen "yanına" değil, kökü ortak olan
    ],
)
def test_spelling_repair(text, expected):
    assert REPAIR(text) == expected


def test_fold_can_keep_case():
    assert fold("ŞOK Iğdır", keep_case=True) == "SOK Igdir"
    assert fold("ŞOK Iğdır") == "sok igdir"


def test_fixes_transform_both_query_and_documents(dataset):
    seen = []

    def build(corpus):
        seen.append(corpus["sok"].text)
        return BM25(corpus, str.split)  # büyük-küçük harfe ve Türkçe harfe duyarlı

    engine = with_fixes(dataset.corpus, build, ["kucuk_harfe_cevir", "ascii_katlama"])
    assert seen == ["sok pozisyonu verin bacaklari kaldirin"]
    assert engine.search("ŞOK POZİSYONU")[0][0] == "sok"
    with pytest.raises(ValueError, match="bilinmeyen düzeltme: yok"):
        with_fixes(dataset.corpus, build, ["yok"])


def test_combined_corruptions_are_controlled():
    question = Query("s1", "Yanığa krem sürülür mü?", "kesif", "onayli")
    typo = combine(question, ["komsu_tus"], set(), seed=3)
    both = combine(question, ["ascii", "komsu_tus"], set(), seed=3)
    # Aynı seed aynı harfi bozar; aradaki tek fark eklenen bozulmadır.
    assert both == fold(typo, keep_case=True) != fold(question.text, keep_case=True)
    assert combine(question, ["ascii", "komsu_tus"], set(), seed=4) != both
    phone = ["komsu_tus", "gundelik", "noktalamasiz", "kucuk_harf", "ascii"]
    text = combine(question, phone, set(), seed=3)
    assert text.isascii() and text == text.lower() and "?" not in text


def test_combine_redraws_a_typo_that_makes_another_word():
    question = Query("s1", "kırık", "kesif", "onayli")
    first = neighbour_key("kırık", random.Random("1:s1:komsu_tus:0"))
    assert combine(question, ["komsu_tus"], set(), seed=1) == first
    assert combine(question, ["komsu_tus"], {fold(first)}, seed=1) not in (first, "kırık")


def test_component_and_fix_names_never_collide():
    from rag_dedektifi.fixes import FIXES

    assert COMPONENTS.keys().isdisjoint(FIXES)
