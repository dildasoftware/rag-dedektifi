"""Kendi projesini inceleyen kullanıcı için kısa ve sade rapor. Bütün sayılar koddan gelir."""

import math
from collections.abc import Sequence
from itertools import count

from rag_dedektifi.diagnosis import REASONS, Miss, diagnosis_section
from rag_dedektifi.fixes import TARGETED_FIX_FOR, TARGETED_FIXES
from rag_dedektifi.lab import MIN_LOSS, VERIFY_SEEDS, Experiment, Finding, FixEffect, Lab, Verdict
from rag_dedektifi.metrics import wilson_interval
from rag_dedektifi.report import verdict_text
from rag_dedektifi.variations import ALL_COMPONENTS, EXTRA_COMPONENTS

FIXED_WEAKNESSES = 3  # düzeltmelerin sınandığı en büyük açık sayısı
FIX_ADVICE = {
    "kucuk_harfe_cevir": "Soruyu aramadan önce Türkçe kurala göre küçük harfe çevirin "
    "(I → ı, İ → i; Python'un lower() işlevi bunu yapmaz).",
    "yazim_duzeltme": "Sorudaki kelimeleri aramadan önce belgelerinizde geçen yazımlarına "
    "yaklaştırın (yanik → yanık).",
    "bitisik_ayirma": "Belgelerinizde geçmeyen bir kelimeyi, iki yarısı da geçiyorsa ayırın "
    "(hangişehirde → hangi şehirde).",
    "uzayan_kisaltma": "Üç ve daha çok yinelenen ünlüyü kısaltın (çoook → çok), sonra yazım "
    "düzeltmeyi uygulayın.",
    "ayrik_birlestirme": "İkiye ayrılmış kelimeyi, birleşiği belgelerinizde geçiyorsa birleştirin "
    "(her kes → herkes), sonra yazım düzeltmeyi uygulayın.",
    "kisa_duzeltme": "Yazım düzeltmeyi üç harfli kelimelere de uygulayın, ama yalnızca tek aday "
    "varsa (kza → kaza).",
    "iki_harf_duzeltme": "Yazım düzeltmede iki harfi yanlış kelimeye de bakın, ama yalnızca tek "
    "aday varsa (bşavruu → başvuru).",
}
SPACE = "bosluk_eksik"


def user_findings(lab: Lab) -> list[Finding]:
    """Rapora girecek deneyler: kaybı büyük her tekil bozulma, en büyüklerinde her düzeltme.

    Yarışlardaki `rule_findings` en güçlü 6 deneyi alır; ikili bileşimler orada tekil açıkları ve
    düzeltmeleri dışarıda bırakabiliyor. Kullanıcı için önemli olan hepsini görmek. Bir bileşim,
    ancak parçalarının hiçbiri tek başına yeterli değilse yazılır. Araştırma bütçesi düzeltmelerin
    hepsine yetmeyebilir; onlar burada, doğrulama sırasında sınanır.
    """
    notable = sorted(
        (e for e in lab.measured if e.is_notable), key=lambda e: (-len(e.lost), e.number)
    )
    single = [e for e in notable if not e.fixes and len(e.components) == 1]
    alone = {e.components[0] for e in single}
    combined = [
        e for e in notable if not e.fixes and len(e.components) > 1 and not alone & {*e.components}
    ]
    weak = [*single, *combined]
    general = [fix for fix in lab.allowed_fixes if fix not in TARGETED_FIXES]
    fixes = [Finding(e.components, (fix,)) for e in weak[:FIXED_WEAKNESSES] for fix in general]
    if "bitisik_ayirma" in lab.allowed_fixes:  # ucuz: yalnızca ilgili açık çıktıysa sınanır
        fixes += [Finding(e.components, ("bitisik_ayirma",)) for e in weak if SPACE in e.components]
    return [Finding(e.components) for e in weak] + fixes


def extra_findings(lab: Lab, name: str) -> list[Finding]:
    """Araştırma bittikten sonra denenen yazım: kaybı büyükse kendisi ve ona özel düzeltmesi."""
    if name not in EXTRA_COMPONENTS:
        raise ValueError(f"{name} ek bir yazım değil")
    lab.budget = lab.spent + lab.cost((name,))  # asıl araştırmanın bütçesine dokunmaz
    if not lab.run((name,)).is_notable:
        return []
    return [Finding((name,)), Finding((name,), (TARGETED_FIX_FOR[name],))]


def _title(finding: Finding) -> str:
    text = " + ".join(ALL_COMPONENTS[c][1] for c in finding.components)
    return {"i": "İ", "ı": "I"}.get(text[0], text[0].upper()) + text[1:]


def finding_title(finding: Finding) -> str:
    """Ekranda gösterilecek ad: kodun iç adı yerine Türkçe açıklama."""
    fix = f" (düzeltme: {' + '.join(finding.fixes)})" if finding.fixes else ""
    return _title(finding) + fix


def _lower_first(text: str) -> str:
    """Cümle ortasına girecek metin; Türkçe kurala göre (İ → i, I → ı)."""
    return {"İ": "i", "I": "ı"}.get(text[0], text[0].lower()) + text[1:]


def _summary(
    lab: Lab,
    weak: Sequence[tuple[Finding, Verdict]],
    ready: tuple[str, Sequence[str], Sequence[tuple[Finding, FixEffect, float]]] | None,
    misses: Sequence[Miss],
) -> list[str]:
    """Raporun başı: ne bulundu, önce ne yapılmalı, ne çözülmeden kalıyor.

    Yeni sayı üretmez; aşağıdaki bölümlerin sayılarını tek yerde toplar.
    """
    lines = ["## Özet: ne yapmalı?", ""]
    found = len(lab.found)
    if weak:
        biggest, verdict = max(weak, key=lambda pair: pair[1].loss)
        others = f" Toplam {len(weak)} yazımda kayıp doğrulandı." if len(weak) > 1 else ""
        lines.append(
            f"- **En büyük açık:** {_title(biggest)}. Bulunan {found} sorunun ortalama "
            f"{_number(verdict.loss)} tanesi kayboluyor.{others}"
        )
    else:
        lines.append(f"- **Yazım hataları:** {nothing_found(lab)}")
    covered: set[tuple[str, ...]] = set()
    if ready:
        file, _, results = ready
        covered = {finding.components for finding, _, _ in results}
        lost = sum(loss for _, _, loss in results)
        back = sum(effect.recovered for _, effect, _ in results)
        clean = results[0][1]
        harm = (
            "düzgün yazılmış hiçbir soruyu bozmadı"
            if not clean.clean_lost
            else f"düzgün yazılmış {_number(clean.clean_lost)} soruyu bozdu"
        )
        lines.append(
            f"- **Önce bunu yapın:** `dedektif/{file}` dosyasını aramanızdan önce çağırın "
            f'(aşağıda "Hazır kod"). Ölçümde ortalama {_number(lost)} kaybın '
            f"{_number(back)} tanesini geri getirdi, {harm}."
        )
    elif weak:
        lines.append("- **Hazır düzeltme:** İşe yaradığı doğrulanan bir düzeltme çıkmadı.")
    if left := [_title(f) for f, _ in weak if f.components not in covered]:
        names = "; ".join([left[0], *map(_lower_first, left[1:])])
        lines.append(
            f"- **Düzeltmesi olmayanlar:** {names}. Bunlar için elimizde işe yarayan bir "
            "düzeltme yok."
        )
    if misses:
        groups = {reason: sum(m.reason == reason for m in misses) for reason in REASONS}
        reason = max(groups, key=lambda r: groups[r])
        what, advice = REASONS[reason]
        lines.append(
            f"- **Yazımdan bağımsız sorun:** Düzgün yazılmış {lab.query_count} sorunun "
            f"{len(misses)} tanesi de bulunamıyor; yazım düzeltmesi bunu çözmez. En sık görülen "
            f"({groups[reason]} soru): {_lower_first(what)}. Öneri: {_lower_first(advice)}."
        )
    lines += [
        "- **Değiştirince:** Değişiklikten önce ve sonra `rag-dedektifi diff .` çalıştırın; "
        "neyin iyileşip neyin bozulduğunu görürsünüz.",
        "",
    ]
    return lines


def _number(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0").replace(".", ",")


def _examples(lab: Lab, finding: Finding, count: int = 2) -> list[str]:
    """Bozuk yazımla kaybolan gerçek sorular: düzgün hali → sorulan hali."""
    pairs = lab.lost_examples(finding.components, VERIFY_SEEDS[0])
    return [f"  - “{clean}” → “{asked}”" for clean, asked in pairs[:count]]


def _highest_loss(lost: int, total: int) -> int:
    """Bu ölçümle bağdaşan en büyük kayıp, yüzde (%95 aralığın üst ucu, yukarı yuvarlanır)."""
    return math.ceil(100 * wilson_interval(lost, total)[1])


def questions_needed() -> int:
    """Hiç kayıp çıkmadığında MIN_LOSS kadar bir kaybı dışlamaya yeten en az soru sayısı."""
    return next(n for n in count(1) if wilson_interval(0, n)[1] < MIN_LOSS)


def nothing_found(lab: Lab) -> str:
    """Bulgu çıkmayınca ne söylenebilir? "Açık yok" demek için soru sayısı çoğu zaman yetmez."""
    total, needed = len(lab.found), questions_needed()
    limit = f"%{round(100 * MIN_LOSS)}"
    # Şüpheli bir kayıp görülüp doğrulanmadıysa "bulunamadı" demek onu gizlerdi.
    verb = "doğrulanmadı" if user_findings(lab) else "bulunamadı"
    text = f"Bu {total} soruyla, en az {limit} kaybettiren bir açık {verb}. "
    if total < needed:
        return text + (
            "Bu, açık yok demek değildir: hiç kayıp görülmeyen bir yazımda bile gerçek kayıp "
            f"%{_highest_loss(0, total)} olabilir. {limit} kaybı dışlamak için düzgün yazımda "
            f"bulunan en az {needed} soru gerekir."
        )
    return text + (
        "Daha küçük kayıplar gözden kaçmış olabilir: hiç kayıp görülmeyen bir yazımda bile "
        f"gerçek kayıp %{_highest_loss(0, total)} olabilir."
    )


def _quiet_table(lab: Lab, singles: dict[str, Experiment], names: list[str]) -> list[str]:
    total = len(lab.found)
    rows = [
        f"| {_title(Finding((c,)))} | {singles[c].changed} / {total} | "
        f"{len(singles[c].lost)} / {total} | %{_highest_loss(len(singles[c].lost), total)} |"
        for c in names
    ]
    return [
        "| Yazım | Değişen soru | Kayıp | Gerçek kayıp en çok |",
        "|---|---:|---:|---:|",
        *rows,
        "",
        "Son sütun, bu kadar soruyla dışlanamayan en büyük kayıptır (%95 aralığın üst ucu; her "
        "yazım için ayrı). Az soruyu değiştiren bir yazım az sınanmış demektir.",
    ]


def _ready_section(
    file: str, fixes: Sequence[str], results: Sequence[tuple[Finding, FixEffect, float]]
) -> list[str]:
    module = file.removesuffix(".py")
    lines = [
        "## Hazır kod",
        "",
        f"`{file}` dosyası bu düzeltmeleri içerir: {', '.join(fixes)}. Ek paket istemez; projenize "
        "kopyalayın:",
        "",
        "```python",
        f"from {module} import Duzeltici",
        "",
        "duzelt = Duzeltici(metinler)  # aranan bütün parçaların metni; bir kez kurulur",
        "sonuclar = arama(duzelt(soru))",
        "```",
        "",
        "Dosyadaki kod, ölçülen kodun aynısıdır. "
        + ("Düzeltmeler birlikte de denendi:" if len(fixes) > 1 else "Sonucu:"),
        "",
        "| Yazım | Kayıp | Geri gelen | Yeni kayıp |",
        "|---|---:|---:|---:|",
    ]
    lines += [
        f"| {_title(finding)} | {_number(loss)} | {_number(effect.recovered)} | "
        f"{_number(effect.newly_lost)} |"
        for finding, effect, loss in results
    ]
    clean = results[0][1]  # düzgün yazımdaki etki yazım hatasına bağlı değil
    return [
        *lines,
        "",
        f"Düzgün yazılmış sorularda {_number(clean.clean_gained)} soru kazandırdı, "
        f"{_number(clean.clean_lost)} soru kaybettirdi.",
        "",
    ]


def plain_report(
    name: str,
    lab: Lab,
    findings: Sequence[Finding],
    verdicts: Sequence[Verdict],
    notes: list[str],
    ready: tuple[str, Sequence[str], Sequence[tuple[Finding, FixEffect, float]]] | None = None,
    misses: Sequence[Miss] = (),
) -> str:
    pairs = list(zip(findings, verdicts, strict=True))
    weak = [(f, v) for f, v in pairs if not f.fixes and v.is_confirmed]
    unsure = [f for f, v in pairs if not f.fixes and not v.is_confirmed]
    fixed = [(f, v) for f, v in pairs if f.fixes and v.is_confirmed]
    useless = [f for f, v in pairs if f.fixes and v.is_real and not v.fix_works]
    lines = [
        f"# {name}: arama inceleme raporu",
        "",
        f"Düzgün yazılmış {lab.query_count} sorunun {len(lab.found)} tanesinde doğru parça "
        "ilk 5'te. Aşağıdaki kayıplar bu sorular üzerinden hesaplandı.",
        "",
        *(f"> **Dikkat:** {note}\n" for note in notes),
        *_summary(lab, weak, ready, misses),
        "## Bulunan açıklar",
        "",
    ]
    if not weak:
        lines += [nothing_found(lab), ""]
    for finding, verdict in weak:
        lines += [f"### {_title(finding)}", "", f"{verdict_text(finding, verdict)}.", ""]
        if examples := _examples(lab, finding):
            lines += ["Kaybolan sorulardan örnekler:", "", *examples, ""]
    lines += ["## Düzeltme önerileri", ""]
    general = [f for f, _ in pairs if {*f.fixes} - TARGETED_FIXES.keys()]
    # Ek yazımlar yazım düzeltmeyle de sınanabilir; onlar "en büyük açıklar" sayısına girmez.
    if tested := len({f.components for f in general if f.components[0] not in EXTRA_COMPONENTS}):
        lines += [f"Düzeltmeler en büyük {tested} açıkta sınandı.", ""]
    for fix, advice in FIX_ADVICE.items():
        if works := [(f, v) for f, v in fixed if f.fixes == (fix,)]:
            lines += [f"**{fix}:** {advice}", ""]
            for finding, verdict in works:
                harm = verdict.fix.newly_lost + verdict.fix.clean_lost
                gain = verdict.fix.clean_gained
                extra = f", düzgün yazımda {_number(gain)} yeni soru bulundu" if gain else ""
                if verdict.fix_repairs:
                    result = (
                        f"ortalama {_number(verdict.loss)} kaybın "
                        f"{_number(verdict.fix.recovered)} tanesi geri geldi"
                    )
                else:
                    result = "**bu yazım hatasını onarmıyor**"
                lines.append(f"- {_title(finding)}: {result}{extra}, {_number(harm)} soru bozuldu.")
            lines.append("")
    if not fixed:
        lines += ["İşe yaradığı doğrulanan bir düzeltme yok.", ""]
    if useless:
        lines += ["İşe yaramayanlar:", ""]
        lines += [*(f"- {f.fixes[0]}: {_title(f)}" for f in useless), ""]
    tried = {f.components for f, _ in pairs if f.fixes}
    if skipped := [_title(f) for f, _ in weak if f.components not in tried]:
        lines += ["Araştırmayı kısa tutmak için şu açıklarda düzeltme denenmedi:", ""]
        lines += [*(f"- {title}" for title in skipped), ""]
    if ready:
        lines += _ready_section(*ready)
    lines += diagnosis_section(misses, lab.query_count)
    if unsure:
        lines += ["## İlk denemede kaybettiren, yeni denemelerde doğrulanmayanlar", ""]
        lines += [*(f"- {_title(finding)}" for finding in unsure), ""]
    singles = {e.components[0]: e for e in lab.measured if not e.fixes and len(e.components) == 1}
    harmless = [c for c in ALL_COMPONENTS if c in singles and not singles[c].is_notable]
    quiet = [c for c in harmless if singles[c].changed]
    absent = [ALL_COMPONENTS[c][1] for c in harmless if not singles[c].changed]
    untried = [ALL_COMPONENTS[c][1] for c in ALL_COMPONENTS if c not in singles]
    lines += ["## Belirgin açık görülmeyen yazımlar", ""]
    lines += _quiet_table(lab, singles, quiet) if quiet else ["Yok."]
    if absent:
        lines += ["", "Hiçbir sorunuzu değiştirmediği için sınanmadı: " + "; ".join(absent) + "."]
    if untried:
        lines += ["", "Bütçe yetmediği için denenmedi: " + "; ".join(untried) + "."]
    lines += [
        "",
        "## Nasıl okunmalı?",
        "",
        "- **DOĞRULANDI:** kayıp, soru sayısına göre rastlantıyla kolay açıklanamaz.",
        "- **SINIRDA:** soru az; daha çok soruyla yeniden bakın.",
        "- Araç yalnızca doğru parçanın bulunup bulunmadığını ölçer; cevabın doğruluğunu ölçmez.",
        "- Bu rapor projenizin sorularını içerir; paylaşmadan önce okuyun.",
        "",
    ]
    return "\n".join(lines)
