"""Kendi projesini inceleyen kullanıcı için kısa ve sade rapor. Bütün sayılar koddan gelir."""

from collections.abc import Sequence

from rag_dedektifi.lab import VERIFY_SEEDS, Finding, Lab, Verdict
from rag_dedektifi.report import verdict_text
from rag_dedektifi.variations import COMPONENTS

FIXED_WEAKNESSES = 3  # düzeltmelerin sınandığı en büyük açık sayısı
FIX_ADVICE = {
    "kucuk_harfe_cevir": "Soruyu aramadan önce Türkçe kurala göre küçük harfe çevirin "
    "(I → ı, İ → i; Python'un lower() işlevi bunu yapmaz).",
    "yazim_duzeltme": "Sorudaki kelimeleri aramadan önce belgelerinizde geçen yazımlarına "
    "yaklaştırın (yanik → yanık).",
}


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
    fixes = [
        Finding(e.components, (fix,)) for e in weak[:FIXED_WEAKNESSES] for fix in lab.allowed_fixes
    ]
    return [Finding(e.components) for e in weak] + fixes


def _title(finding: Finding) -> str:
    text = " + ".join(COMPONENTS[c][1] for c in finding.components)
    return {"i": "İ", "ı": "I"}.get(text[0], text[0].upper()) + text[1:]


def _number(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0").replace(".", ",")


def _examples(lab: Lab, finding: Finding, count: int = 2) -> list[str]:
    """Bozuk yazımla kaybolan gerçek sorular: düzgün hali → sorulan hali."""
    pairs = lab.lost_examples(finding.components, VERIFY_SEEDS[0])
    return [f"  - “{clean}” → “{asked}”" for clean, asked in pairs[:count]]


def plain_report(
    name: str, lab: Lab, findings: Sequence[Finding], verdicts: Sequence[Verdict], notes: list[str]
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
        "## Bulunan açıklar",
        "",
    ]
    if not weak:
        lines += ["Denenen yazımlarda, en az %10 kaybettiren bir açık doğrulanmadı.", ""]
    for finding, verdict in weak:
        lines += [f"### {_title(finding)}", "", f"{verdict_text(finding, verdict)}.", ""]
        if examples := _examples(lab, finding):
            lines += ["Kaybolan sorulardan örnekler:", "", *examples, ""]
    lines += ["## Düzeltme önerileri", ""]
    if tested := len({f.components for f, _ in pairs if f.fixes}):
        lines += [f"Düzeltmeler en büyük {tested} açıkta sınandı.", ""]
    for fix, advice in FIX_ADVICE.items():
        if works := [(f, v) for f, v in fixed if f.fixes == (fix,)]:
            lines += [f"**{fix}:** {advice}", ""]
            for finding, verdict in works:
                harm = verdict.fix.newly_lost + verdict.fix.clean_lost
                lines.append(
                    f"- {_title(finding)}: ortalama {_number(verdict.loss)} kaybın "
                    f"{_number(verdict.fix.recovered)} tanesi geri geldi, "
                    f"{_number(harm)} soru bozuldu."
                )
            lines.append("")
    if not fixed:
        lines += ["İşe yaradığı doğrulanan bir düzeltme yok.", ""]
    if useless:
        lines += ["İşe yaramayanlar:", ""]
        lines += [*(f"- {f.fixes[0]}: {_title(f)}" for f in useless), ""]
    if unsure:
        lines += ["## İlk denemede kaybettiren, yeni denemelerde doğrulanmayanlar", ""]
        lines += [*(f"- {_title(finding)}" for finding in unsure), ""]
    singles = {e.components[0]: e for e in lab.measured if not e.fixes and len(e.components) == 1}
    quiet = [c for c in COMPONENTS if c in singles and not singles[c].is_notable]
    untried = [COMPONENTS[c][1] for c in COMPONENTS if c not in singles]
    lines += ["## Belirgin açık görülmeyen yazımlar", ""]
    lines += [
        f"- {_title(Finding((c,)))} ({len(singles[c].lost)} / {len(lab.found)} kayıp)"
        for c in quiet
    ] or ["Yok."]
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
