"""Ajanın çalışmasını JSON ve okunabilir Markdown olarak yazar.

Tablolardaki sayılar koddan gelir. Ajanın kendi cümleleri ayrıca işaretlenir.
"""

import json
from dataclasses import asdict

from rag_dedektifi.agent import Run
from rag_dedektifi.lab import VERIFY_SEEDS, Finding, Lab, Verdict
from rag_dedektifi.metrics import wilson_interval


def verdict_name(finding: Finding) -> str:
    name = " + ".join(finding.components)
    return f"{name} (düzeltme: {' + '.join(finding.fixes)})" if finding.fixes else name


def score(verdicts: list[Verdict]) -> dict[str, float]:
    """Yöntemleri karşılaştırmak için puan; yalnızca bağımsız doğrulamaya dayanır."""
    confirmed = [v for v in verdicts if v.is_confirmed]
    return {
        "bulgu": len(verdicts),
        "dogrulanan": len(confirmed),
        "en_buyuk_kayip": max((v.loss for v in confirmed), default=0),
        "en_iyi_duzeltme_net": max((v.fix.net for v in confirmed if v.fix), default=0),
    }


QUIET = "BELİRGİN AÇIK YOK"


def verdict_text(finding: Finding, verdict: Verdict) -> str:
    """Bağımsız doğrulamanın tek cümlelik sonucu."""
    low, high = wilson_interval(verdict.loss, verdict.total)
    rate = (
        f"{verdict.total} sorudan ortalama {verdict.loss:.1f} kayıp "
        f"(%{100 * verdict.loss / verdict.total:.1f}, güven aralığı "
        f"%{100 * low:.0f}–%{100 * high:.0f})"
    )
    if not verdict.is_real:
        return f"DOĞRULANMADI: {rate}; bulgu sayılacak kadar büyük değil"
    text = f"DOĞRULANDI: {rate}"
    if not verdict.is_certain:
        text = f"SINIRDA: {rate}; bu kadar soruyla kesin değil, daha çok soruyla sınayın"
    if len(finding.components) > 1 and verdict.unnecessary:
        text = f"KISMEN: {rate}, ama etkisi görülmeyen bozulma var: "
        text += ", ".join(verdict.unnecessary)
    if (fix := verdict.fix) is not None:
        works = "düzeltme işe yarıyor" if verdict.fix_works else "düzeltme İŞE YARAMIYOR"
        if verdict.fix_works and not verdict.fix_repairs:
            works = "düzeltme BU YAZIMI ONARMIYOR, yalnızca düzgün yazımda kazandırıyor"
        text += (
            f"; {works} (bozuk yazımda {fix.recovered:.1f} düzelen, {fix.newly_lost:.1f} yeni "
            f"kayıp; düzgün yazımda {fix.clean_gained:.1f} kazanılan, {fix.clean_lost:.1f} bozulan)"
        )
    return text


def findings_json(findings: list[Finding], verdicts: list[Verdict], lab: Lab) -> str:
    """Kullanıcı raporundaki bulguların programla okunan hâli; oranlar 0-1 arasında."""
    rows = [
        {
            "bozulma": list(finding.components),
            "duzeltme": list(finding.fixes),
            "karar": verdict_text(finding, verdict).split(":")[0],
            "kayip": verdict.loss / verdict.total,
            "duzeltme_ise_yariyor": verdict.fix_works,
            "duzeltme_yazimi_onariyor": verdict.fix_repairs if verdict.fix else None,
            "duzeltme_net": verdict.fix.net / verdict.total if verdict.fix else None,
        }
        for finding, verdict in zip(findings, verdicts, strict=True)
    ]
    # Denenip belirgin kayıp çıkmayanlar da yazılır: "sorun yok" ile "denenmedi" karışmasın.
    reported = {finding.components for finding in findings if not finding.fixes}
    rows += [
        {
            "bozulma": list(e.components),
            "duzeltme": [],
            "karar": QUIET,
            "kayip": len(e.lost) / e.total,
            "duzeltme_ise_yariyor": None,
            "duzeltme_yazimi_onariyor": None,
            "duzeltme_net": None,
        }
        for e in lab.measured
        if len(e.components) == 1
        and not e.fixes
        and not e.is_notable
        and e.components not in reported
    ]
    return json.dumps(rows, ensure_ascii=False, indent=2)


def to_json(lab: Lab, run: Run, verdicts: list[Verdict], details: dict) -> str:
    content = {
        **details,
        "durma_nedeni": run.stop_reason,
        "puan": score(verdicts),
        "temiz_soru": lab.query_count,
        "temizde_bulunan": len(lab.found),
        "harcanan_arama": lab.spent,
        "arama_butcesi": lab.budget,
        "bulgular": [
            {**asdict(f), "dogrulama": asdict(v), "sonuc": verdict_text(f, v)}
            for f, v in zip(run.findings, verdicts, strict=True)
        ],
        "deneyler": [asdict(e) for e in lab.measured],
        "adimlar": [asdict(s) for s in run.steps],
    }
    return json.dumps(content, ensure_ascii=False, indent=2)


def to_markdown(lab: Lab, run: Run, verdicts: list[Verdict], details: dict) -> str:
    replies = [step.reply for step in run.steps]
    lines = [
        f"# RAG Dedektifi raporu: {details['arama']}",
        "",
        f"- Veri seti: {details['veri_seti']}",
        f"- Ajanın modeli: {details['llm']['model']}",
        f"- Deneyim hafızası: {', '.join(details.get('hafiza', [])) or 'yok'}",
        f"- Durma nedeni: {run.stop_reason}",
        f"- Tur: {len(run.steps)} ({sum(not s.valid for s in run.steps)} geçersiz cevap)",
        f"- Arama: {lab.spent} / {lab.budget}",
        f"- Modelin toplam süresi: {sum(r.seconds for r in replies):.0f} saniye",
        f"- Token: {sum(r.prompt_tokens for r in replies)} girdi, "
        f"{sum(r.output_tokens for r in replies)} çıktı",
        f"- Deneylerin paydası: temiz yazımda bulunan {len(lab.found)} / {lab.query_count} soru",
        "",
        "## Bulgular",
        "",
        f"Her bulgu, ajanın görmediği {len(VERIFY_SEEDS)} yeni rastgele denemeyle kod tarafından "
        "sınandı. Büyük harf gibi rastgele olmayan bozulmalarda yeni deneme aynı metni üretir; "
        "onların bağımsız sınavı ayrı test sorularıyla yapılır. SINIRDA yazan bulgular az soruya "
        "dayanır: kayıp, güven aralığının altında önemsiz olabilir.",
        "",
    ]
    if not run.findings:
        lines += ["Ajan bulgu yazmadı.", ""]
    for finding, verdict in zip(run.findings, verdicts, strict=True):
        lines += [f"### {verdict_name(finding)}", "", f"**{verdict_text(finding, verdict)}**", ""]
        if len(finding.components) > 1:
            shares = ", ".join(f"{c} {g:+.1f}" for c, g in verdict.contributions.items())
            lines += [f"Çıkarıldığında azalan kayıp: {shares}", ""]
    lines += [
        "## Deneyler",
        "",
        "| # | Bozulma | Düzeltme | Kayıp | Düzelen | Yeni kayıp | Temizde kazanılan "
        "| Temizde bozulan |",
        "|---:|---|---|---:|---:|---:|---:|---:|",
    ]
    for e in lab.measured:
        effects = (e.recovered, e.newly_lost, e.clean_gained, e.clean_lost)
        extra = [len(ids) for ids in effects] if e.fixes else ["–"] * len(effects)
        cells = [e.number, " + ".join(e.components), " + ".join(e.fixes) or "–", len(e.lost)]
        lines.append("| " + " | ".join(str(cell) for cell in [*cells, *extra]) + " |")
    lines += ["", "## Ajanın adımları", ""]
    for step in run.steps:
        action = json.dumps(step.action, ensure_ascii=False)
        lines += [
            f"**Tur {step.number}.** {step.hypothesis or '(geçersiz cevap)'}",
            "",
            f"- Gerekçe: {step.reason or '–'}",
            f"- İşlem: `{action}`",
            "- Sonuç: " + step.result.replace("\n", "; "),
            "",
        ]
    return "\n".join(lines)
