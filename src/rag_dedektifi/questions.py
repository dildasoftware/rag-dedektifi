"""Soru dosyası olmayan projeler için soru hazırlama: parçaları seçer, yazılan soruları denetler.

Soruyu insan ya da kullanıcının seçtiği bir yapay zekâ yazar; bu modül hiçbir yere bağlanmaz.
Kuralların gerekçesi ve sınanması: docs/soru-yazma.md
"""

import csv
import hashlib
import random
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from rag_dedektifi.local import FOLDER, LocalError, _read_rows, read_table

DRAFT, GUIDE = "taslak.csv", "soru-yonergesi.md"
COLUMNS = ("parca", "uslup", "soru", "kanit", "metin")
MAX_RUN = 3  # soru ile parçada art arda en çok bu kadar ortak kelime
# Üslup -> içerik kelimelerinin parçada geçebilecek en az ve en çok kısmı.
STYLES = {"terim": (0.40, 0.60), "gunluk": (0.01, 0.39)}
STEM, SHORT_STEM = 5, 4
LONG, SHORTEST = 20, 6  # önce uzun parçalar seçilir; yetmezse en az 6 kelimelikler
MAX_TEXT = 5000  # Excel hücresi daha uzununu taşımakta zorlanır; denetim tam metinle yapılır
# İçerik taşımayan kelimeler oranı şişirmesin.
STOPWORDS = {
    word[:STEM]
    for word in (
        "ve ile bir bu şu o da de için mi mı mu mü ne nasıl kim kimden nerede neresi nereden "
        "hangi kaç kadar çok en daha hep ben beni bana var yok ya veya olur olmalı gerekir "
        "gerekiyor"
    ).split()
}

GUIDE_TEXT = """# Soru yazma yönergesi

`taslak.csv` dosyasındaki her satır için `soru` ve `kanit` sütunlarını doldurun. İsterseniz kendiniz
yazın, isterseniz bu yönergeyi ve dosyayı bir yapay zekâya verin.

> **Gizlilik:** `taslak.csv` belgelerinizden metin içerir. Belgeleriniz gizliyse dosyayı dışarıdaki
> bir servise göndermeyin. RAG Dedektifi hiçbir yere veri göndermez.

1. **Satır başına bir soru.** Gerçek bir kullanıcının ağzından, düzgün yazımla ve soru işaretiyle.
2. **Kanıt:** cevabı veren sözleri `metin` sütunundan harfi harfine kopyalayın.
3. **Belgenin cümlesini kopyalamayın:** soru ile metinde art arda en çok 3 kelime ortak olabilir.
4. **Üslup sütununa uyun:**
   - `terim`: konunun terimlerini bilen biri. İçerik kelimelerinin %40-60'ı metinde geçsin.
   - `gunluk`: günlük dille soran biri. %40'tan azı geçsin, ama en az bir kelime ortak olsun.
5. **"Bu metne göre", "5. madde" gibi göndermeler kullanmayın.**
6. **Uygun olmayan satırı boş bırakın:** içindekiler listesi, yarım cümle, artık geçersiz bilgi.
7. Aramayı denemeyin; sonucu bilerek yazılan soru ölçümü bozar.

Örnek (metin: "Ödünç alınan kitaplar on beş gün içinde iade edilmelidir."):

| uslup | soru | kanit |
|---|---|---|
| terim | Kitabı kaç gün içinde teslim etmem gerekiyor? | on beş gün içinde |
| gunluk | Aldığım romanı en geç ne zaman getireyim, gün sınırı var mı? | on beş gün içinde |

Bitince aynı komutu yeniden çalıştırın: `rag-dedektifi questions .`
"""


def stems(text: str) -> list[str]:
    """Kelimelerin ilk harfleri; ekler ortaklığı gizlemesin diye."""
    return [w[:STEM] for w in re.findall(r"\w+", text.replace("İ", "i").replace("I", "ı").lower())]


def same_stem(first: str, second: str) -> bool:
    """Kısa kökün ekli hâli de sayılır: iade - iadesi."""
    short, long = sorted((first, second), key=len)
    return first == second or (len(short) >= SHORT_STEM and long.startswith(short))


def longest_shared_run(question: str, passage: str) -> int:
    """Soruda ve parçada art arda geçen en uzun ortak kelime dizisi."""
    passage_stems, longest = stems(passage), 0
    previous = [0] * (len(passage_stems) + 1)
    for word in stems(question):
        current = [0] * (len(passage_stems) + 1)
        for i, other in enumerate(passage_stems, 1):
            if same_stem(word, other):
                current[i] = previous[i - 1] + 1
                longest = max(longest, current[i])
        previous = current
    return longest


def shared_ratio(question: str, passage: str) -> float:
    """Sorunun içerik kelimelerinin parçada geçen kısmı."""
    content, known = [s for s in stems(question) if s not in STOPWORDS], set(stems(passage))
    if not content:
        return 1.0
    return sum(any(same_stem(s, p) for p in known) for s in content) / len(content)


def style_of(passage_id: str) -> str:
    """Üslubu parçanın kimliği belirler; yazan, kolayına geleni seçemesin."""
    return sorted(STYLES)[hashlib.sha256(f"703:{passage_id}".encode()).digest()[0] % 2]


def problems(question: str, evidence: str, passage: str, limits: tuple[float, float]) -> list[str]:
    """Sorunun uymadığı kurallar; boşsa soru kullanılabilir."""
    found = []
    if not evidence.strip():
        found.append("kanıt boş")
    elif " ".join(evidence.split()) not in " ".join(passage.split()):
        found.append("kanıt parçada yok")
    if (run := longest_shared_run(question, passage)) > MAX_RUN:
        found.append(f"art arda {run} ortak kelime")
    ratio = shared_ratio(question, passage)
    if not limits[0] <= ratio <= limits[1]:
        level = "kolay" if ratio > limits[1] else "zor"
        found.append(f"fazla {level}: içerik kelimelerinin %{100 * ratio:.0f}'i parçada")
    if re.search(r"\bmadde|bu metne|bu kanuna göre", question.lower()):
        found.append("maddeye ya da metne gönderme")
    if not question.endswith("?"):
        found.append("soru işareti yok")
    return found


def write_draft(project: Path, passages: Mapping[str, str], count: int, seed: int) -> int:
    """Rastgele parçalarla doldurulacak taslağı ve yönergeyi yazar; satır sayısını döndürür."""
    words = {i: len(text.split()) for i, text in passages.items() if "|" not in i}
    chosen = [i for i, n in words.items() if n >= SHORTEST]
    if not chosen:
        raise LocalError(f"en az {SHORTEST} kelimelik parça yok; soruları kendiniz yazın")
    random.Random(seed).shuffle(chosen)
    chosen = sorted(chosen, key=lambda i: words[i] < LONG)[:count]
    folder = project / FOLDER
    (folder / GUIDE).write_text(GUIDE_TEXT, encoding="utf-8")
    # utf-8-sig: Excel Türkçe harfleri doğru açsın.
    with (folder / DRAFT).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        for i in chosen:
            writer.writerow((i, style_of(i), "", "", " ".join(passages[i].split())[:MAX_TEXT]))
    return len(chosen)


@dataclass(frozen=True)
class Review:
    accepted: list[tuple[str, str, str]]  # (soru, parça, kanıt): bu çalıştırmada eklenenler
    rejected: list[tuple[int, str, list[str]]]  # (satır, soru, sorunlar)
    empty: int
    total: int  # sorular.csv içindeki bütün sorular


def collect(project: Path, passages: Mapping[str, str]) -> Review:
    """Taslaktaki dolu satırları denetler; uyanları sorular.csv dosyasının sonuna ekler."""
    folder = project / FOLDER
    questions = folder / "sorular.csv"
    known = {question for _, question, _ in _read_rows(questions)}
    accepted, rejected, empty = [], [], 0
    for line, row in read_table(folder / DRAFT, ("parca", "soru", "kanit"))[0]:
        passage_id, question = row["parca"], " ".join(row["soru"].split())
        if not question:
            empty += 1
            continue
        if question in known:  # önceki çalıştırmada eklendi
            continue
        if passage_id not in passages:
            reason = f"'{passage_id}' diye bir parça yok (Excel kimliği tarihe çevirmiş olabilir)"
            rejected.append((line, question, [reason]))
            continue
        limits = STYLES[style_of(passage_id)]
        if found := problems(question, row["kanit"], passages[passage_id], limits):
            rejected.append((line, question, found))
            continue
        known.add(question)
        accepted.append((question, passage_id, row["kanit"]))
    if accepted:
        _append(questions, accepted)
    return Review(accepted, rejected, empty, len(known))


def _append(path: Path, accepted: list[tuple[str, str, str]]) -> None:
    """Var olan satırlara, sütunlara ve kodlamaya dokunmadan sona ekler."""
    _, header, delimiter, encoding = read_table(path, ("soru", "dogru"))
    ends_with_newline = path.read_bytes().endswith(b"\n")
    try:
        with path.open("a", encoding=encoding, newline="") as file:
            if not ends_with_newline:
                file.write("\n")
            writer = csv.writer(file, delimiter=delimiter, lineterminator="\n")
            for question, passage_id, _ in accepted:
                values = {"soru": question, "dogru": passage_id}
                writer.writerow([values.get(name, "") for name in header])
    except UnicodeEncodeError as error:
        raise LocalError(f"{path.name} dosyasını UTF-8 olarak kaydedip yeniden deneyin") from error
