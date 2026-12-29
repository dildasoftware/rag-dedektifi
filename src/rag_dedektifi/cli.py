"""Komut satırı. Komutların listesi: `rag-dedektifi --help`."""

import argparse
import json
import random
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Collection, Mapping
from contextlib import ExitStack
from functools import partial
from importlib.metadata import version
from pathlib import Path
from statistics import mean

from rag_dedektifi import change
from rag_dedektifi.agent import Step, investigate
from rag_dedektifi.baselines import (
    POLICIES,
    rule_findings,
    shortlist_policy,
    stepwise_policy,
    ucb_policy,
)
from rag_dedektifi.bm25 import BM25
from rag_dedektifi.compare import RUNS, compare, load_scores, record_run, signed_rank_p
from rag_dedektifi.dataset import SPLITS, Dataset, DatasetError, Passage, load_dataset
from rag_dedektifi.detect import SHOWN, scan, suggestions
from rag_dedektifi.diagnosis import BELOW, diagnose
from rag_dedektifi.evaluation import Retriever, evaluate
from rag_dedektifi.exam import measure
from rag_dedektifi.experience import Memory, learn, save
from rag_dedektifi.external import ExternalError, SearchLimitReached
from rag_dedektifi.failure import DEFAULT_K, first_relevant_rank
from rag_dedektifi.first_aid import fetch_source, write_corpus
from rag_dedektifi.fixes import FIXES, QUERY_FIXES, TARGETED_FIXES, with_fixes, with_query_fixes
from rag_dedektifi.hybrid import HybridSearch
from rag_dedektifi.lab import Lab, LabError, ShuffledLab, Verdict
from rag_dedektifi.llm import LLMError, Ollama
from rag_dedektifi.local import FOLDER as LOCAL_FOLDER
from rag_dedektifi.local import (
    LocalError,
    build_dataset,
    copy_example,
    create,
    is_local,
    open_local,
)
from rag_dedektifi.local import warnings as quality_notes
from rag_dedektifi.plain_report import (
    extra_findings,
    finding_title,
    nothing_found,
    plain_report,
    questions_needed,
    user_findings,
)
from rag_dedektifi.projects import ProjectError, connect, load_project, open_search
from rag_dedektifi.questions import DRAFT, GUIDE, collect, write_draft
from rag_dedektifi.ready_code import proven, save_code, together
from rag_dedektifi.report import (
    findings_json,
    score,
    to_json,
    to_markdown,
    verdict_name,
    verdict_text,
)
from rag_dedektifi.stress import stress_repeated
from rag_dedektifi.text import ANALYZERS
from rag_dedektifi.variations import EXTRA_COMPONENTS
from rag_dedektifi.wiki_eval import write_wiki_dataset

DIST = "rag-dedektifi"
DEFAULT_DATASET = Path("data/ilk-yardim")
WIKI_DATASET = Path("data/turkce-rag-eval")
ENGINES = ("bm25", "anlamsal", "hibrit")
MEMORY = Path("deneyim")
MODEL_NAMES = ("minilm", "e5-small", "bge-m3")


Builder = Callable[[Mapping[str, Passage]], Retriever]


def engine_builder(args: argparse.Namespace) -> tuple[str, Builder]:
    """Seçilen aramayı kuran işlevi, sonuç dosyasında kullanılacak adıyla birlikte verir."""
    if getattr(args, "opened", None):  # kullanıcının kendi projesi
        return "yerel", lambda corpus: args.opened
    if args.project:
        opened: list[Retriever] = []

        def real(corpus: Mapping[str, Passage]) -> Retriever:
            if not opened:  # Dış program bir kez başlar; bütün deneyler onu paylaşır.
                search = open_search(args.project, args.search, corpus)
                opened.append(args.resources.enter_context(search))
            return opened[0]

        return f"dis-{args.search}", real

    def keyword(corpus: Mapping[str, Passage]) -> Retriever:
        return BM25(corpus, ANALYZERS[args.analyzer])

    if args.engine == "bm25":
        return f"bm25-{args.analyzer}", keyword
    # numpy ve model yalnızca gerekince yüklenir; BM25 ek paket istemez.
    from rag_dedektifi.dense import MODELS, DenseSearch, load_encoder

    spec = MODELS[args.model]
    encode = load_encoder(spec)

    def semantic(corpus: Mapping[str, Passage]) -> Retriever:
        return DenseSearch(corpus, spec, encode)

    if args.engine == "anlamsal":
        return f"anlamsal-{args.model}", semantic
    name = f"hibrit-{args.analyzer}-{args.model}"
    return name, lambda corpus: HybridSearch(keyword(corpus), semantic(corpus))


def open_user_project(args: argparse.Namespace) -> Dataset:
    """Kullanıcının kendi projesini başlatır, parçalarını ve sorularını okur."""
    folder = args.project.resolve()
    if getattr(args, "memory", None):
        raise LocalError("deneyim hafızası kendi projenizde henüz kullanılamıyor")
    search = open_local(folder, args.python)
    args.opened = args.resources.enter_context(search)
    args.search, args.dataset = "ara", Path(folder.name)
    return build_dataset(search.passages(), folder / LOCAL_FOLDER / "sorular.csv")


def run_questions(args: argparse.Namespace) -> int:
    """İlk çalıştırmada doldurulacak taslağı yazar, sonrakilerde yazılan soruları denetler."""
    draft = args.project / LOCAL_FOLDER / DRAFT
    again = f"rag-dedektifi questions {args.project}"
    passages = args.resources.enter_context(open_local(args.project, args.python)).passages()
    if not draft.exists():
        count = write_draft(args.project, passages, args.count, args.seed)
        print(f"{count} parça seçildi: {draft}")
        print(
            f"Soruları {draft.with_name(GUIDE)} dosyasındaki kurallara göre yazın ya da yazdırın."
        )
        print("Taslak belgelerinizden metin içerir; gizliyse dışarıdaki bir servise göndermeyin.")
        print(f"Sonra aynı komut soruları denetler: {again}")
        return 0
    review = collect(args.project, passages)
    for line, question, reasons in review.rejected[:20]:
        print(f"  Satır {line}: {question}\n    düzeltin: {'; '.join(reasons)}")
    print(
        f"{len(review.accepted)} soru eklendi, {len(review.rejected)} soru düzeltilmeli, "
        f"{review.empty} satır boş. sorular.csv: {review.total} soru"
    )
    if review.accepted:
        print(
            "\nKod, sorunun doğal olup olmadığını anlayamaz. Rastgele seçilen şu soruları okuyun;"
        )
        print("birden fazlası hatalıysa hepsini gözden geçirin:")
        sample = random.Random(args.seed).sample(review.accepted, min(10, len(review.accepted)))
        for question, _, evidence in sample:
            print(f"  - {question}\n      cevap: {evidence}")
    if review.total:
        print(
            "\nÖlçüm yalnızca düzgün yazımda bulunan soruları kullanır; en az "
            f"{questions_needed()} olmalı. Kaçının bulunduğunu görün: "
            f"rag-dedektifi check {args.project}"
        )
    return 0


def run_check(dataset: Dataset, args: argparse.Namespace) -> int:
    """Bağlantıyı düzgün yazılmış sorularla dener; bozuk yazım kullanmaz."""
    started = time.monotonic()
    missed = []
    for query in dataset.queries.values():
        ranking = [passage_id for passage_id, _ in args.opened.search(query.text, limit=10)]
        rank = first_relevant_rank(ranking, dataset.qrels[query.id])
        if rank is None or rank > DEFAULT_K:
            missed.append(query)
    total, found = len(dataset.queries), len(dataset.queries) - len(missed)
    seconds = (time.monotonic() - started) / total
    print(f"Bağlantı çalışıyor: {len(dataset.corpus)} parça, {total} soru")
    print(f"Düzgün yazımda doğru parçası ilk 5'te olan soru: {found} / {total}")
    print(f"Bir arama yaklaşık {seconds:.2f} saniye sürüyor")
    for query in missed[:3]:
        correct = ", ".join(sorted(dataset.qrels[query.id]))
        print(f"  Bulunamadı: {query.text} (beklenen: {correct})")
    if args.opened.repeated:
        print(
            f"DİKKAT {args.opened.repeated} aramada aynı kimlik birden çok kez geldi; ilki "
            "sayılır. Sorularınız sayfa ya da belge düzeyindeyse bu normaldir. Değilse "
            "dizininizde aynı parça iki kez olabilir"
        )
    if not found:
        print(
            "HATA hiçbir sorunun doğru parçası bulunamadı. ara() ile parcalar() aynı kimlikleri "
            "kullanıyor mu, sorular.csv doğru parçaları gösteriyor mu?",
            file=sys.stderr,
        )
        return 1
    for note in quality_notes(found, dataset):
        print(f"DİKKAT {note}")
    # Denediğimiz projelerde inceleme, bulunan soru başına 17-70 arama yaptı.
    fewest, most = (max(1, round(n * found * seconds / 60)) for n in (15, 70))
    minutes = f"{fewest}-{most}" if fewest < most else f"{most}"
    print(
        f"İnceleme genelde {15 * found}-{70 * found} arama yapar (yaklaşık {minutes} dakika). "
        "Aramanız ücretli ya da yavaşsa sınır koyun: "
        f"--max-searches {max(500, 10 * total)}"
    )
    print(f"Sıradaki adım: rag-dedektifi inspect {args.project}")
    return 0


def run_diff(dataset: Dataset, args: argparse.Namespace) -> int:
    """İlk kez: bugünkü ölçümü saklar. Sonra: aramanın bugünkü haliyle karşılaştırır."""
    folder = args.project / LOCAL_FOLDER
    path = folder / change.NAME
    before = change.load(path) if path.exists() else None
    texts = change.make_texts(dataset)
    if before and not args.save:
        # Bozuk yazımlar ilk ölçümden alınır; belgeler değişse bile aynı metinler aranır.
        texts |= {q: e["metin"] for q, e in before["sorular"].items() if q in texts}
    needed = change.search_count(texts)
    if args.max_searches is not None and needed > args.max_searches - args.opened.search_count:
        raise LocalError(f"karşılaştırma {needed} arama gerektiriyor; --max-searches buna yetmiyor")
    print(f"{len(texts)} soru, {needed} arama ile ölçülüyor...", flush=True)
    now = change.take(dataset, args.opened, texts)
    if before is None or args.save:
        path.write_text(json.dumps(now, ensure_ascii=False, indent=1), encoding="utf-8")
        found = sum(entry["bulundu"][change.CLEAN] for entry in now["sorular"].values())
        print(f"Düzgün yazımda bulunan: {found} / {len(texts)}")
        print(f"Bugünkü ölçüm saklandı: {path}")
        print(f"Aramanızda bir şey değiştirince yeniden: rag-dedektifi diff {args.project}")
        return 0
    result = change.compare(before, now)
    for warning in result.warnings:
        print(f"DİKKAT {warning}")
    for line in change.verdicts(result):
        print(line)
    for sign, questions in (("+", result.gained), ("-", result.lost)):
        for question in questions[:5]:
            print(f"  {sign} {question}")
        if len(questions) > 5:
            print(f"  {sign} ... ve {len(questions) - 5} soru daha")
    output = folder / "karsilastirma.md"
    output.write_text(change.change_report(args.dataset.name, result), encoding="utf-8")
    print(f"Ayrıntı: {output}")
    print(f"Yeni hali başlangıç yapmak için: rag-dedektifi diff {args.project} --save")
    return 0


def run_inspect(dataset: Dataset, args: argparse.Namespace) -> int:
    """Dil modeli kullanmadan araştırır ve sade raporu projenin `dedektif` klasörüne yazar."""
    limit = args.max_searches
    if limit is not None and limit < 5 * len(dataset.queries):
        raise LocalError(
            f"--max-searches en az {5 * len(dataset.queries)} olmalı (soru sayısının 5 katı); "
            "daha azıyla anlamlı bir sonuç çıkmaz"
        )
    args.opened.max_searches = limit
    _, build = engine_builder(args)
    lab = make_lab(dataset, args, build, args.seed)
    if limit is not None:  # kalan aramaların en az üçte biri doğrulamaya kalır
        lab.budget = min(lab.budget, 2 * (limit - args.opened.search_count) // 3)
    print(f"{len(lab.found)} soruyla, en çok {lab.budget} arama ile deneniyor...", flush=True)
    ucb_policy(lab, random.Random(args.seed))
    lab.allow(TARGETED_FIXES)
    planned, findings, verdicts = user_findings(lab), [], []
    print(f"{len(planned)} bulgu yeni denemelerle sınanıyor...", flush=True)
    notes = quality_notes(len(lab.found), dataset)
    try:
        for finding in planned:
            verdicts.append(lab.verify(finding))
            findings.append(finding)
    except SearchLimitReached:
        left = "; ".join(verdict_name(finding) for finding in planned[len(findings) :])
        notes.append(f"Arama sınırı ({limit}) dolduğu için sınanamayanlar: {left}.")
        print(f"DİKKAT {notes[-1]}")
    else:
        # Ayrı aşama: yukarıdaki sonuçlar, bu yazımlar hiç denenmemiş gibi kalır.
        waiting = list(EXTRA_COMPONENTS)
        try:
            while waiting:
                for finding in extra_findings(lab, waiting[0]):
                    verdicts.append(lab.verify(finding))
                    findings.append(finding)
                waiting.pop(0)
        except SearchLimitReached:
            left = "; ".join(EXTRA_COMPONENTS[name][1] for name in waiting)
            notes.append(f"Arama sınırı ({limit}) dolduğu için denenmeyen ek yazımlar: {left}.")
            print(f"DİKKAT {notes[-1]}")
    output = args.project / LOCAL_FOLDER / "rapor.md"
    ready = None
    if works := proven(findings, verdicts):
        try:
            fixes, results = together(lab, works)
        except SearchLimitReached:
            notes.append(
                f"Arama sınırı ({limit}) dolduğu için düzeltmeler birlikte denenemedi; "
                "hazır kod yazılmadı."
            )
            print(f"DİKKAT {notes[-1]}")
        else:
            if results:
                ready = save_code(output.parent, fixes).name, fixes, results
    misses = []
    try:
        misses = diagnose(dataset, args.opened, lab.missed)
    except SearchLimitReached:
        notes.append(f"Arama sınırı ({limit}) dolduğu için bulunamayan sorular incelenemedi.")
        print(f"DİKKAT {notes[-1]}")
    report = plain_report(args.dataset.name, lab, findings, verdicts, notes, ready, misses)
    output.write_text(report, "utf-8")
    output.with_suffix(".json").write_text(findings_json(findings, verdicts, lab), "utf-8")
    for finding, verdict in zip(findings, verdicts, strict=True):
        if verdict.is_confirmed:
            print(f"- {finding_title(finding)}: {verdict_text(finding, verdict)}")
    if not any(verdict.is_confirmed for verdict in verdicts):
        print(nothing_found(lab))
    print(f"Projenizde {args.opened.search_count} arama yapıldı")
    if below := sum(miss.reason == BELOW for miss in misses):
        print(
            f"Düzgün yazıldığı halde bulunamayan {len(misses)} sorunun {below} tanesinde doğru "
            "parça 6-20. sırada kalmış"
        )
    if ready:
        print(f"Hazır düzeltme kodu: {output.with_name(ready[0])}")
    print(f"Rapor: {output} (programlar için: {output.with_suffix('.json').name})")
    return 0


def make_lab(
    dataset: Dataset, args: argparse.Namespace, build: Builder, seed: int, split: str = "kesif"
) -> Lab:
    """Ajan ve basit yöntemler için aynı deney ortamı. `test` bölümünü yalnızca sınav açar."""
    # Hafızadaki düzeltmeler hep sorgu tarafında ölçülür; hafızayla çalışan da öyle ölçmeli.
    query_only = args.project or args.memory
    if query_only:
        allowed = QUERY_FIXES
    else:
        # Hibrit düzeltmesi anlamsal aramaya BM25 ekler; diğer aramalarda bir şey değiştirmez.
        allowed = {n: t for n, t in FIXES.items() if n != "hibrit" or args.engine == "anlamsal"}
    systems: dict[tuple[str, ...], Retriever] = args.__dict__.setdefault("systems", {})

    def system(fixes: Collection[str]) -> Retriever:
        # Dizini kurmak uzun sürer; aynı çalıştırmadaki ortamlar paylaşır.
        key = tuple(fixes)
        if key not in systems:
            if query_only:
                # Sorgu düzeltmesi dizini değiştirmez; belgeler bir kez işlenir.
                if "dizin" not in args:
                    args.dizin = build(dataset.corpus)
                systems[key] = with_query_fixes(dataset.corpus, args.dizin, fixes)
            else:
                systems[key] = with_fixes(dataset.corpus, build, fixes)
        return systems[key]

    kind = ShuffledLab if getattr(args, "shuffled", False) else Lab
    return kind(dataset, system, split, seed, experiments=args.experiments, fixes=allowed)


def search_kind(args: argparse.Namespace) -> str:
    if args.project:
        return args.project.kinds[args.search]
    return "kelime" if args.engine == "bm25" else args.engine


def load_memory(dataset_name: str, args: argparse.Namespace) -> Memory | None:
    if not args.memory:
        return None
    memory = Memory.load(args.memory, dataset_name, search_kind(args))
    names = [f"{e.dataset}/{e.search}" for e in memory.experiences]
    print(f"Hafıza: {len(names)} sistem ({', '.join(names) or 'kullanılabilir deneyim yok'})")
    return memory


def save_run(
    args: argparse.Namespace, search: str, method: str, seed: int, lab: Lab, verdicts: list[Verdict]
) -> None:
    """Koşunun puanını karşılaştırma için kaydeder ve ekrana yazar."""
    row = {
        "veri_seti": args.dataset.name,
        "arama": search,
        "deneyler": args.experiments,
        "yontem": method + "-karisik" * args.shuffled,
        "seed": seed,
        **score(verdicts),
        "harcanan_arama": lab.spent,
    }
    record_run(row)
    print(f"Koşu: {json.dumps(row, ensure_ascii=False)}", flush=True)


def run_compare(args: argparse.Namespace) -> int:
    """Kaydedilmiş koşularda iki yöntemi, proje başına bir gözlemle karşılaştırır."""
    scores = load_scores(args.runs)
    for budget in sorted({experiments for experiments, _, _ in scores}):
        differences = compare(scores, args.first, args.second, budget)
        if not differences:
            continue
        print(f"{budget} deney: {args.first} - {args.second}")
        for system, difference in differences.items():
            print(f"  {system:45} {difference:+.2f}")
        values = list(differences.values())
        wins, losses = sum(d > 0 for d in values), sum(d < 0 for d in values)
        print(
            f"  ortalama {mean(values):+.2f}; {wins} projede önde, {losses} projede geride; "
            f"p = {signed_rank_p(values):.3f}"
        )
    return 0


def run_learn(dataset: Dataset, args: argparse.Namespace) -> int:
    """Bir sistemi baştan sona ölçüp deneyim hafızasına ekler."""
    name, build = engine_builder(args)
    lab = make_lab(dataset, args, build, seed=0)
    experience = learn(lab, args.dataset.name, name, search_kind(args))
    for component, loss in sorted(experience.losses.items(), key=lambda item: -item[1]):
        fixes = ", ".join(
            f"{f} %{100 * n:+.0f}" for f, n in experience.fixes.get(component, {}).items()
        )
        print(f"  {component:20} kayıp %{100 * loss:4.1f}   {fixes}")
    print(f"Deneyim: {save(experience, args.memory)}")
    return 0


def run_baselines(dataset: Dataset, args: argparse.Namespace) -> int:
    """Basit yöntemleri birkaç seed ile çalıştırır ve doğrulanan bulgularını sayar."""
    name, build = engine_builder(args)
    rows = []
    policies = dict(POLICIES)
    if memory := load_memory(args.dataset.name, args):
        policies["adimli-hafiza"] = partial(stepwise_policy, memory=memory)
        policies["ucb-hafiza"] = partial(ucb_policy, memory=memory)
        policies["liste-rastgele"] = partial(shortlist_policy, memory=memory)
    if args.methods:
        if unknown := set(args.methods) - policies.keys():
            print(f"HATA bilinmeyen yöntem: {', '.join(sorted(unknown))}", file=sys.stderr)
            return 1
        policies = {method: policies[method] for method in args.methods}
    for policy, explore in policies.items():
        for seed in range(args.seed, args.seed + args.repeats):
            lab = make_lab(dataset, args, build, seed)
            explore(lab, random.Random(seed))
            findings = rule_findings(lab)
            verdicts = [lab.verify(finding) for finding in findings]
            save_run(args, name, policy, seed, lab, verdicts)
            texts = [
                verdict_name(f) + ": " + verdict_text(f, v)
                for f, v in zip(findings, verdicts, strict=True)
            ]
            rows.append({"yontem": policy, "seed": seed, "bulgular": texts})
    output = Path("results") / f"basit-{args.dataset.name}-{name}-b{args.experiments}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ayrıntı: {output}")
    return 0


def run_exam(dataset: Dataset, args: argparse.Namespace) -> int:
    """`kesif` sorularında araştırır, bildirdiklerini `--split` sorularında ölçer.

    Sonucu ekrana yazmaz: bütün işler bitmeden kimse görmesin (docs/son-sinav.md).
    """
    name, build = engine_builder(args)
    memory = load_memory(args.dataset.name, args)
    # Hafızayı yalnızca kelime araması kullanır; modelli aramada önerilen yöntem düz UCB'dir.
    use_memory = search_kind(args) == "kelime"
    if use_memory and not (memory and memory.experiences):
        print("HATA kelime aramasında deneyim hafızası gerekli", file=sys.stderr)
        return 1
    findings = {}
    for seed in range(args.seed, args.seed + args.repeats):
        lab = make_lab(dataset, args, build, seed)
        ucb_policy(lab, random.Random(seed), memory if use_memory else None)
        findings[seed] = rule_findings(lab)
    result = measure(make_lab(dataset, args, build, 0, args.split), findings)
    head = {"veri_seti": args.dataset.name, "arama": name, "bolum": args.split}
    head["yontem"] = "ucb-hafiza" if use_memory else "ucb"
    output = Path("results") / f"sinav-{args.dataset.name}-{name}-{args.split}-{args.seed}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({**head, **result}, ensure_ascii=False, indent=2), "utf-8")
    print(f"Ölçüm bitti: {output}")
    return 0


def run_agent(dataset: Dataset, args: argparse.Namespace) -> int:
    """Ajanı çalıştırır, bulgularını doğrular ve raporu yazar. `test` bölümüne dokunmaz."""
    llm = Ollama(args.llm, args.seed, args.ollama_url, args.think)
    try:
        llm_details = llm.describe()
    except LLMError as error:
        print(f"HATA {error}", file=sys.stderr)
        return 1
    name, build = engine_builder(args)
    lab = make_lab(dataset, args, build, args.seed)
    print(f"{name}: temiz {lab.query_count} sorunun {len(lab.found)} tanesi ilk 5'te")

    def show(step: Step) -> None:
        action = json.dumps(step.action, ensure_ascii=False)
        print(f"\nTur {step.number} ({step.reply.seconds:.0f} sn): {step.hypothesis}")
        print(f"  İşlem: {action}\n  Sonuç: {step.result}", flush=True)

    memory = load_memory(args.dataset.name, args)
    run = investigate(lab, llm, on_step=show, memory=memory)
    print(f"\nDurdu: {run.stop_reason}. Bulgular yeni denemelerle sınanıyor...", flush=True)
    verdicts = [lab.verify(finding) for finding in run.findings]
    details = {
        "veri_seti": args.dataset.name,
        "arama": name,
        "llm": llm_details,
        "seed": args.seed,
        "dusunme": args.think,
        "karisik_sonuc": args.shuffled,
        "hafiza": [f"{e.dataset}/{e.search}" for e in memory.experiences] if memory else [],
    }
    safe_model = re.sub(r"[^\w.-]+", "-", args.llm)  # Windows dosya adında ":" olamaz.
    output = (
        Path("results") / f"ajan-{args.dataset.name}-{name}-{safe_model}{'-think' * args.think}"
        f"{'-hafiza' * bool(args.memory)}{'-karisik' * args.shuffled}"
        f"-b{args.experiments}-seed{args.seed}"
    )
    output.parent.mkdir(exist_ok=True)
    for suffix, text in (
        (".json", to_json(lab, run, verdicts, details)),
        (".md", to_markdown(lab, run, verdicts, details)),
    ):
        output.with_name(output.name + suffix).write_text(text, encoding="utf-8")
    for finding, verdict in zip(run.findings, verdicts, strict=True):
        print(f"- {' + '.join(finding.components)}: {verdict_text(finding, verdict)}")
    if not run.failed:  # yarıda kalan koşu karşılaştırmaya girmez
        save_run(args, name, f"ajan{'-hafiza' * bool(memory)}", args.seed, lab, verdicts)
    print(f"Rapor: {output}.md")
    return int(run.failed)


def review_page(dataset: Dataset) -> str:
    """Soru ve doğru parça eşleşmelerini insan onayı için Markdown olarak yazar."""
    lines = ["# Soru onay listesi", ""]
    for query in dataset.queries.values():
        lines += [f"## {query.id}: {query.text}", "", f"Durum: {query.status}", ""]
        for passage_id in sorted(dataset.qrels[query.id]):
            passage = dataset.corpus[passage_id]
            lines.append(f"- **{passage.title}** (`{passage_id}`): {passage.text}")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    # Windows'ta çıktı bir dosyaya yönlendirilince Türkçe harfler bozulmasın.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="rag-dedektifi")
    parser.add_argument("--version", action="version", version=f"rag-dedektifi {version(DIST)}")
    commands = parser.add_subparsers(
        dest="command",
        required=True,
        metavar="komut",
        title="komutlar (ayrıntı: rag-dedektifi KOMUT --help)",
    )
    # Kendi projesini sınayan kullanıcının üç adımı.
    start = commands.add_parser("init", help="kendi projeniz için doldurulacak iki dosyayı açar")
    check = commands.add_parser("check", help="kendi projenizin bağlantısını dener")
    inspect = commands.add_parser("inspect", help="kendi projenizi inceler ve rapor yazar")
    questions = commands.add_parser(
        "questions", help="sorunuz yoksa: parça seçer, yazılan soruları denetler"
    )
    questions.add_argument("--count", type=int, default=100, help="taslağa kaç parça konsun")
    questions.add_argument("--seed", type=int, default=1)
    changed = commands.add_parser(
        "diff", help="aramanızı değiştirince ne kazandığınızı ve kaybettiğinizi gösterir"
    )
    changed.add_argument("--save", action="store_true", help="bugünkü hali yeni başlangıç yapar")
    changed.add_argument("--max-searches", type=int, help="projeye en çok kaç arama gitsin")
    for command in (start, questions, check, inspect, changed):
        command.add_argument("project", type=Path, help="projenizin ana klasörü")
    demo = commands.add_parser("demo", help="hazır bir örnek projeyi yazar ve inceler")
    demo.add_argument("project", type=Path, nargs="?", default=Path("rag-dedektifi-ornek"))
    for command in (inspect, demo):
        command.add_argument("--seed", type=int, default=1)
        command.add_argument(
            "--experiments", type=int, default=15, help="bütçe: kaç tam deneye yetecek arama"
        )
        command.add_argument(
            "--max-searches",
            type=int,
            help="projeye en çok kaç arama gitsin (ücretli servis)",
        )
    # Araştırma komutları yardım listesinde görünmez; docs/gelistirme.md anlatır.
    corpus = commands.add_parser(
        "corpus", description="ilk yardım belgelerinden corpus.jsonl üretir"
    )
    corpus.add_argument("--source", type=Path, help="belgelerin yerel kopyası (yoksa indirilir)")
    wiki = commands.add_parser("wiki", description="Vikipedi tabanlı ikinci veri setini indirir")
    wiki.add_argument("--dataset", type=Path, default=WIKI_DATASET)
    validate = commands.add_parser("validate", description="veri setini doğrular")
    review = commands.add_parser("review", description="onay listesini yazar")
    review.add_argument("--output", type=Path, default=Path("results/onay-listesi.md"))
    measure = commands.add_parser("evaluate", description="bir aramayı temiz sorularla ölçer")
    strain = commands.add_parser("stress", description="yazım bozulmalarına dayanıklılığı ölçer")
    strain.add_argument("--seed", type=int, default=1, help="ilk seed")
    strain.add_argument("--repeats", type=int, default=10, help="kaç farklı seed denensin")
    detective = commands.add_parser("agent", description="ajanı çalıştırır (Ollama gerekir)")
    detective.add_argument("--llm", required=True, help="Ollama modeli, örneğin gemma4:e4b")
    detective.add_argument("--think", action="store_true", help="modelin düşünme modunu açar")
    detective.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    simple = commands.add_parser(
        "baseline", description="rastgele, sabit ve UCB yöntemlerini çalıştırır"
    )
    simple.add_argument("--repeats", type=int, default=5, help="kaç farklı seed denensin")
    simple.add_argument("--methods", nargs="+", help="yalnızca bu yöntemler, örneğin: ucb adimli")
    versus = commands.add_parser(
        "compare", description="kaydedilmiş koşularda iki yöntemi karşılaştırır"
    )
    versus.add_argument("first")
    versus.add_argument("second")
    versus.add_argument("--runs", type=Path, nargs="+", default=[RUNS], help="koşu dosyaları")
    final = commands.add_parser(
        "exam", description="bildirilen açıkları başka bir soru bölümünde ölçer"
    )
    final.add_argument("--repeats", type=int, default=5, help="kaç farklı seed denensin")
    # `test` bir kez kullanılabilir; bu yüzden varsayılan değildir.
    final.add_argument("--split", choices=SPLITS, default="kesif")
    for command in (detective, simple, final):
        command.add_argument("--seed", type=int, default=1)
        command.add_argument("--memory", type=Path, help="deneyim hafızası klasörü (önce: learn)")
        command.add_argument(
            "--experiments", type=int, default=15, help="bütçe: kaç tam deneye yetecek arama"
        )
    for command in (detective, simple):
        command.add_argument(
            "--shuffled",
            action="store_true",
            help="sınav: yönteme yanlış deneylerin sonucunu gösterir",
        )
    study = commands.add_parser("learn", description="bir sistemi ölçüp deneyim hafızasına ekler")
    study.add_argument("--memory", type=Path, default=MEMORY)
    study.set_defaults(experiments=0)  # öğrenme bütçe harcamaz
    for command, engine in (
        (measure, "bm25"),
        (strain, "bm25"),
        (detective, "anlamsal"),
        (simple, "anlamsal"),
        (study, "bm25"),
        (final, "bm25"),
    ):
        command.add_argument("--engine", choices=ENGINES, default=engine)
        command.add_argument("--model", choices=MODEL_NAMES, default="e5-small")
        command.add_argument("--analyzer", choices=ANALYZERS, default="ilk5")
        command.add_argument("--project", type=Path, help="dış proje klasörü (önce: connect)")
        command.add_argument("--search", help="dış projenin arama biçimi (varsayılan: ilki)")
    for command in (questions, check, inspect, changed, measure, strain, detective, simple):
        command.add_argument("--python", help="projenizin Python'u (varsayılan: kendisi bulur)")
    link = commands.add_parser(
        "connect", description="bir dış projeyi indirir ve sorularını hazırlar"
    )
    link.add_argument("project", type=Path, help="örneğin projeler/turkish-regulation-rag")
    for command in (measure, strain):
        command.add_argument("--split", choices=SPLITS, default="kesif")
    for command in (corpus, validate, review, measure, strain, detective, simple, study, final):
        command.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args(argv)
    with ExitStack() as args.resources:
        try:
            return run(args)
        except (
            ExternalError,
            LabError,
            LocalError,
            ProjectError,
            subprocess.CalledProcessError,
        ) as error:
            print(f"HATA {error}", file=sys.stderr)
            return 1


def run(args: argparse.Namespace) -> int:
    if args.command == "init":
        found = scan(args.project) if args.project.is_dir() else None
        for path in create(args.project, suggestions(found) if found else ""):
            print(f"Oluşturuldu: {path}")
        if found.candidates:
            print("Projenizde aramaya benzeyen işlevler (kodunuz okundu, çalıştırılmadı):")
            for candidate in found.candidates[:SHOWN]:
                print(f"  {candidate.title}")
            print("arama.py dosyasının sonunda ilki için bir başlangıç var; siz denetleyin.")
        elif found.files:
            print("Aramayı yapan işlev bulunamadı; dedektif/arama.py dosyasını siz doldurun.")
        if found.notebooks and not found.candidates:
            print("Aramanız not defterindeyse (.ipynb) önce bir .py dosyasına taşıyın.")
        print(f"İki dosyayı doldurun, sonra: rag-dedektifi check {args.project}")
        print(f"Hazır sorunuz yoksa arama.py yeter; sonra: rag-dedektifi questions {args.project}")
        return 0
    if args.command == "questions":
        return run_questions(args)
    if args.command == "demo":
        copy_example(args.project)
        print(f"Örnek proje yazıldı: {args.project}")
        args.python = sys.executable  # örnek hiçbir paket istemez
        args.command = "inspect"
    if args.command in ("check", "inspect", "diff") or is_local(getattr(args, "project", None)):
        if args.command in ("connect", "learn", "exam"):
            raise LocalError(f"{args.command} komutu kendi projeniz için gerekmez")
        return run_measurement(open_user_project(args), args)
    if getattr(args, "project", None):
        args.project = load_project(args.project)
        args.dataset = args.project.dataset
        if args.command != "connect":
            args.search = args.search or next(iter(args.project.searches))
    if args.command == "compare":
        return run_compare(args)
    if args.command == "connect":
        connect(args.project)

    if args.command == "corpus":
        output = args.dataset / "corpus.jsonl"
        if args.source:
            count = write_corpus(args.source, output)
        else:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                fetch_source(Path(folder))
                count = write_corpus(Path(folder), output)
        print(f"{count} parça yazıldı: {output}")
        return 0

    if args.command == "wiki":
        write_wiki_dataset(args.dataset)

    try:
        dataset = load_dataset(args.dataset)
    except DatasetError as error:
        print(f"HATA {error}", file=sys.stderr)
        return 1
    if args.command == "review":
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(review_page(dataset), encoding="utf-8")
        print(f"Onay listesi: {args.output}")
        return 0
    return run_measurement(dataset, args)


def run_measurement(dataset: Dataset, args: argparse.Namespace) -> int:
    """Veri seti hazır olan komutlar."""
    if args.command == "check":
        return run_check(dataset, args)
    if args.command == "inspect":
        return run_inspect(dataset, args)
    if args.command == "diff":
        return run_diff(dataset, args)
    if args.command == "agent":
        return run_agent(dataset, args)
    if args.command == "exam":
        return run_exam(dataset, args)
    if args.command == "learn":
        return run_learn(dataset, args)
    if args.command == "baseline":
        return run_baselines(dataset, args)
    if args.command in ("evaluate", "stress"):
        name, build = engine_builder(args)
        engine = build(dataset.corpus)
        if args.command == "evaluate":
            report = evaluate(dataset, engine, args.split)
        else:
            seeds = range(args.seed, args.seed + args.repeats)
            report = stress_repeated(dataset, engine, args.split, seeds)
        output = Path("results") / f"{args.command}-{args.dataset.name}-{name}-{args.split}.json"
        output.parent.mkdir(exist_ok=True)
        content = {"veri_seti": args.dataset.name, "arama": name, **report}
        output.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
        note = " (geçici: insan onayı olmayan sorular var)" if report["gecici"] else ""
        print(f"{args.dataset.name} / {name} / {args.split}: {report['soru_sayisi']} soru{note}")
        if args.command == "evaluate":
            for metric, value in report["metrikler"].items():
                print(f"  {metric:10} {value:.3f}")
        else:
            print(f"  Temizde bulunan soru: {report['temizde_bulunan']}")
            print(f"  {'':20} hatalı soru   bozuk yazımda bulma")
            for category, row in report["kategoriler"].items():
                failed = f"{row['hatali_soru']:4.1f} / {row['denenen_soru']:4.1f}"
                print(f"  {category:20} {failed}   {row['bozuk_bulma']:.3f}")
            low, high = report["farkli_hata_araligi"]
            print(f"  Farklı hata: {report['farkli_hata']:.1f} ({low}-{high})")
            print(f"  Bütün bozuk yazımlarda bulma: {report['bozuk_bulma']:.3f}")
        print(f"Ayrıntı: {output}")
        return 0
    queries = dataset.queries.values()
    print(f"Geçerli: {len(dataset.corpus)} parça, {len(queries)} soru")
    print("Bölüm:", dict(Counter(query.split for query in queries)))
    print("Durum:", dict(Counter(query.status for query in queries)))
    return 0
