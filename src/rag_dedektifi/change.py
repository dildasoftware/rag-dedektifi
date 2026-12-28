"""Aramada bir şey değişince ne kazanıldı, ne kaybedildi? Saklanan ölçümle bugünküyü karşılaştırır.

Bozuk yazımlar ilk ölçümde bir kez üretilir ve saklanır: iki ölçüm harfi harfine aynı metinleri
arar, fark yeni bir rastgele hatadan gelemez.
"""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from math import comb
from pathlib import Path

from rag_dedektifi.dataset import Dataset
from rag_dedektifi.evaluation import Retriever
from rag_dedektifi.failure import DEFAULT_K, first_relevant_rank
from rag_dedektifi.local import LocalError
from rag_dedektifi.variations import ALL_COMPONENTS, combine, known_words

NAME = "onceki.json"
FORMAT = 1
CLEAN = "duzgun"
# Hazır kodun onarabildiği yazımlar; her biri soru başına bir arama ekler.
KINDS = ("ascii", "buyuk_harf", "harf_eksik", "bosluk_eksik", "uzayan_harf", "ayri_yazma")
SEED = 1
# Düzgün ve bozuk yazım için iki ayrı karar veriliyor; 0,05 ikiye bölünür.
CERTAIN = 0.05 / 2

Texts = Mapping[str, Mapping[str, str]]  # soru → yazım → aranan metin


def make_texts(dataset: Dataset) -> dict[str, dict[str, str]]:
    vocabulary = known_words(dataset)
    result = {}
    for query in dataset.queries.values():
        asked = {kind: combine(query, (kind,), vocabulary, SEED) for kind in KINDS}
        changed = {kind: text for kind, text in asked.items() if text != query.text}
        result[query.text] = {CLEAN: query.text, **changed}
    return result


def search_count(texts: Texts) -> int:
    return sum(len(by_kind) for by_kind in texts.values())


def take(dataset: Dataset, search: Retriever, texts: Texts) -> dict:
    """Bugünkü ölçüm: her soru ve yazım için doğru parça ilk 5'te mi?"""
    questions = {}
    for query_id, query in dataset.queries.items():
        correct = dataset.qrels[query_id]
        found = {}
        for kind, text in texts[query.text].items():
            ranking = [i for i, _ in search.search(text, limit=DEFAULT_K)][:DEFAULT_K]
            found[kind] = first_relevant_rank(ranking, correct) is not None
        questions[query.text] = {
            "dogru": sorted(correct),
            "metin": dict(texts[query.text]),
            "bulundu": found,
        }
    passages = {i: p.text for i, p in dataset.corpus.items()}
    encoded = json.dumps(passages, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return {
        "bicim": FORMAT,
        "parcalar": {
            "sayi": len(passages),
            "kelime": round(sum(len(t.split()) for t in passages.values()) / len(passages)),
            "ozet": hashlib.sha256(encoded).hexdigest(),
        },
        "sorular": questions,
    }


def load(path: Path) -> dict:
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["bicim"] == FORMAT:
            return saved
    except (ValueError, KeyError, TypeError):
        pass
    raise LocalError(f"{path} okunamadı. Dosyayı silin; bir sonraki `diff` yeni ölçüm saklar")


def chance(gained: int, lost: int) -> float:
    """Kazanç ve kayıp eşit olasılıklı olsaydı bu kadar dengesizlik ne sıklıkta çıkardı?

    Kesin, iki yönlü işaret testi. Değişmeyen sorular bilgi vermez, sayılmaz.
    """
    total = gained + lost
    tail = sum(comb(total, k) for k in range(min(gained, lost) + 1))
    return min(1.0, 2 * tail / 2**total)


@dataclass(frozen=True)
class Change:
    rows: dict[str, tuple[int, int, int, int, int]]  # yazım → (soru, önce, şimdi, kazanç, kayıp)
    gained: list[str]
    lost: list[str]
    better: int  # bozuk yazımların toplamında öncekinden çok bulunan soru sayısı
    worse: int
    warnings: list[str] = field(default_factory=list)


def compare(before: dict, now: dict) -> Change:
    """Yalnızca iki ölçümde de bulunan sorular karşılaştırılır."""
    old, new = before["sorular"], now["sorular"]
    common = [question for question in new if question in old]
    if not common:
        raise LocalError("iki ölçümde ortak soru yok; karşılaştırılamaz. Yenisi için: --save")
    rows = {}
    for kind in (CLEAN, *KINDS):
        pairs = [
            (old[q]["bulundu"][kind], new[q]["bulundu"][kind])
            for q in common
            if kind in new[q]["bulundu"] and kind in old[q]["bulundu"]
        ]
        if pairs:
            rows[kind] = (
                len(pairs),
                sum(a for a, _ in pairs),
                sum(b for _, b in pairs),
                sum(b and not a for a, b in pairs),
                sum(a and not b for a, b in pairs),
            )

    def spoiled(entry: dict) -> int:
        return sum(found for kind, found in entry["bulundu"].items() if kind != CLEAN)

    shifts = [spoiled(new[q]) - spoiled(old[q]) for q in common]
    clean = {q: (old[q]["bulundu"][CLEAN], new[q]["bulundu"][CLEAN]) for q in common}
    warnings = []
    if len(common) < len(new) or len(common) < len(old):
        warnings.append(
            f"Sorular değişmiş: {len(new) - len(common)} yeni, {len(old) - len(common)} silinmiş. "
            f"Yalnızca ortak {len(common)} soru karşılaştırıldı."
        )
    if moved := sum(old[q]["dogru"] != new[q]["dogru"] for q in common):
        warnings.append(
            f"{moved} sorunun doğru parçası değişmiş. Belgeleri yeniden böldüyseniz bu beklenir; "
            "yoksa fark aramadan değil soru dosyasından geliyor olabilir."
        )
    a, b = before["parcalar"], now["parcalar"]
    if a["ozet"] != b["ozet"]:
        warnings.append(
            f"Belgeler ya da parçalar değişmiş: {a['sayi']} parça (ortalama {a['kelime']} kelime) "
            f"→ {b['sayi']} parça (ortalama {b['kelime']} kelime). Fark yalnızca arama ayarından "
            "gelmeyebilir; parça azalıp uzadıkça ilk 5'e girmek kolaylaşır."
        )
    return Change(
        rows,
        [q for q, (was, is_now) in clean.items() if is_now and not was],
        [q for q, (was, is_now) in clean.items() if was and not is_now],
        sum(shift > 0 for shift in shifts),
        sum(shift < 0 for shift in shifts),
        warnings,
    )


def verdict(name: str, gained: int, lost: int) -> str:
    if not gained + lost:
        return f"{name}: hiçbir soru değişmedi."
    count = f"{gained} soru daha iyi, {lost} soru daha kötü"
    if chance(gained, lost) < CERTAIN:
        return f"{name}: {'İYİLEŞTİ' if gained > lost else 'KÖTÜLEŞTİ'}. {count}."
    return f"{name}: kesin değil, fark şans olabilir. {count}."


def verdicts(change: Change) -> list[str]:
    lines = [verdict("Düzgün yazım", len(change.gained), len(change.lost))]
    if len(change.rows) > 1:
        lines.append(verdict("Bozuk yazımlar", change.better, change.worse))
    return lines


def change_report(name: str, change: Change) -> str:
    lines = [
        f"# {name}: önce ve şimdi",
        "",
        *(f"- **{line}**" for line in verdicts(change)),
        "",
        *(f"> **Dikkat:** {warning}\n" for warning in change.warnings),
        "| Yazım | Soru | Önce bulunan | Şimdi bulunan | Kazanılan | Kaybedilen |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for kind, (total, was, is_now, gained, lost) in change.rows.items():
        title = "düzgün yazım" if kind == CLEAN else ALL_COMPONENTS[kind][1]
        lines.append(f"| {title} | {total} | {was} | {is_now} | {gained} | {lost} |")
    for title, questions in (
        ("Kazanılan", change.gained),
        ("Kaybedilen", change.lost),
    ):
        lines += ["", f"## {title} sorular (düzgün yazım): {len(questions)}", ""]
        lines += [f"- {question}" for question in questions] or ["Yok."]
    lines += [
        "",
        "## Nasıl okunmalı?",
        "",
        f"- Bulunan: doğru parça ilk {DEFAULT_K} sonuçta.",
        "- **Kesin değil:** bu kadar küçük bir fark rastlantıyla da çıkar; daha çok soru ekleyin.",
        "- İki ölçüm harfi harfine aynı metinleri aradı.",
        "- Aynı ayarı bu sorulara bakarak defalarca değiştirirseniz sonuç iyimser olur; son kararı "
        "hiç bakmadığınız sorularla verin.",
        "- Bu dosya projenizin sorularını içerir; paylaşmadan önce okuyun.",
        "",
    ]
    return "\n".join(lines)
