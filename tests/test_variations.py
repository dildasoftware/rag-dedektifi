import random

import pytest

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import Dataset, Passage, Query
from rag_dedektifi.stress import stress, stress_repeated
from rag_dedektifi.text import tokens_folded, tokens_prefix
from rag_dedektifi.variations import (
    CATEGORIES,
    NEIGHBOURS,
    as_spoken,
    ascii_full,
    colloquial,
    combine,
    deletion,
    make_variations,
    missing_space,
    mobile,
    neighbour_key,
    no_punctuation,
    transposition,
    upper,
)

RNG = random.Random(0)


def query(text):
    return Query("s1", text, "kesif", "onayli")


def test_letter_case_and_ascii():
    assert ascii_full("Iğdır, İstanbul: bağımlılık", RNG) == "Igdir, Istanbul: bagimlilik"
    assert upper("Iğdır, istanbul: çalıştırılabilir", RNG) == "IĞDIR, İSTANBUL: ÇALIŞTIRILABİLİR"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ne yapmalıyım?", "Ne yapmalıyım?"),
        ("Yanığa ne yapılır?", "Yanığa napılır?"),
        ("Yapıyorum, geliyorsun, bitiyor", "Yapıyom, geliyosun, bitiyo"),
        ("Yarın yapacağım, gideceğim", "Yarın yapıcam, gidicem"),
        ("Krem sürülür mü, çıkarmalı mıyım?", "Krem sürülürmü, çıkarmalımıyım?"),
        ("Yorum yok, mide nasıl", "Yorum yok, mide nası"),
    ],
)
def test_colloquial_rules(text, expected):
    assert colloquial(text, RNG) == expected


@pytest.mark.parametrize(
    "protected",
    [
        "3.11",
        "--volume",
        "https://örnek.com/ığ",
        r"C:\Users\Işık",
        "/etc/şifre",
        "`docker süz`",
        "dosyalarım.txt",
        "112",
    ],
)
def test_technical_text_survives_every_category(protected):
    text = f"çalıştırılabilir {protected} yükleniyor"
    for transform, _, _ in CATEGORIES.values():
        for seed in range(20):
            assert protected in transform(text, random.Random(seed))


def test_typos_change_one_word_and_keep_its_first_letter():
    for seed in range(50):
        rng = random.Random(seed)
        assert len(deletion("bağımlılık", rng)) == 9
        assert sorted(transposition("bağımlılık", rng)) == sorted("bağımlılık")
        typo = neighbour_key("bağımlılık", rng)
        assert sum(a != b for a, b in zip("bağımlılık", typo, strict=True)) == 1
        assert typo[0] == "b"
    assert deletion("su ne mi", random.Random(0)) == "su ne mi"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("değer", {"deer"}),
        ("Dikkat", {"Dikat"}),
        ("program", {"purogram"}),
        ("Tren", {"Tiren"}),
        ("Kredi kullanımı", {"Kiredi kullanımı", "Kredi kulanımı"}),
        ("su kanaması https://grup.com/kredi", {"su kanaması https://grup.com/kredi"}),
        ("bağ ağrısı", {"bağ ağrısı"}),  # ğ ünlüler arasında değilse kalır
    ],
)
def test_words_written_as_spoken(text, expected):
    assert {as_spoken(text, random.Random(seed)) for seed in range(20)} == expected


def test_spoken_form_that_makes_another_known_word_is_skipped():
    text = combine(query("madde nedir"), ["okundugu_gibi"], {"made", "madde", "nedir"}, seed=1)
    assert text == "madde nedir"


def test_turkish_keyboard_neighbours():
    assert set(NEIGHBOURS["a"]) == set("qwsz")
    assert {"p", "ü"} <= set(NEIGHBOURS["ğ"])
    assert all(a in NEIGHBOURS[b] for a, near in NEIGHBOURS.items() for b in near)


def test_punctuation_space_and_mobile():
    assert no_punctuation("112'yi arayın, hemen!", RNG) == "112yi arayın hemen"
    assert missing_space("kırık kol", RNG) == "kırıkkol"
    text = mobile("Yanığa krem sürülür mü?", random.Random(1))
    assert text.isascii() and text == text.lower() and "?" not in text


def test_variations_are_repeatable_distinct_and_recorded():
    first = make_variations(query("Yanığa krem sürülür mü?"), set(), seed=42)
    assert first == make_variations(query("Yanığa krem sürülür mü?"), set(), seed=42)
    assert first != make_variations(query("Yanığa krem sürülür mü?"), set(), seed=43)
    texts = [v.text for v in first]
    assert len(set(texts)) == len(texts) and "Yanığa krem sürülür mü?" not in texts
    assert {v.category for v in first} == set(CATEGORIES)
    [spelling] = [v for v in first if v.category == "noktalamasiz"]
    assert spelling.changes == ((22, "?", ""),)


def test_typo_that_makes_another_known_word_needs_review():
    known = {"kir", "kirk", "krik", "kiri", "krk", "kiik", "kirı"}
    statuses = {v.text: v.status for v in make_variations(query("kırık"), known, 1, 30)}
    assert statuses["kırk"] == "inceleme"  # sayı olan "kırk"
    assert statuses["kirik"] == "kural"


def test_stress_counts_one_failure_per_query_and_category():
    corpus = {i: Passage(i, "", t) for i, t in {"a": "yanık", "b": "kol", "c": "yok"}.items()}
    queries = {"s1": query("yanık"), "s2": Query("s2", "deprem", "kesif", "onayli")}
    data = Dataset(corpus, queries, {"s1": frozenset("a"), "s2": frozenset("b")})
    report = stress(data, BM25(corpus, tokens_folded), "kesif", seed=1)
    assert report["temizde_bulunan"] == 1
    # "bulma" iki soruyu da kapsar: "yanık" bulunur, "deprem" hiç bulunmaz.
    ascii_row = {"denenen_soru": 1, "hatali_soru": 0, "bozuk_bulma": 1}
    assert report["kategoriler"]["ascii"] == ascii_row
    typo = report["kategoriler"]["harf_eksik"]
    assert (typo["denenen_soru"], typo["hatali_soru"], typo["bozuk_bulma"]) == (1, 1, 0)
    assert len(report["hatalar"]) > report["farkli_hata"]
    repeated = stress_repeated(data, BM25(corpus, tokens_folded), "kesif", seeds=[1, 1])
    assert repeated["farkli_hata"] == report["farkli_hata"]
    assert repeated["bozuk_bulma"] == pytest.approx(report["bozuk_bulma"])


def test_prefix_tokens():
    assert tokens_prefix("Yanığa YANIKLAR kol") == ["yanig", "yanik", "kol"]
