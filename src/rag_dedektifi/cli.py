"""Komut satırı. Komutların listesi: `rag-dedektifi --help`."""

import argparse
import json
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Collection, Mapping
from contextlib import ExitStack
from functools import partial
from pathlib import Path

from rag_dedektifi.agent import Step, investigate
from rag_dedektifi.baselines import (
    POLICIES,
    rule_findings,
    shortlist_policy,
    stepwise_policy,
    ucb_policy,
)
from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import SPLITS, Dataset, DatasetError, Passage, load_dataset
from rag_dedektifi.evaluation import Retriever, evaluate
from rag_dedektifi.experience import Memory, learn, save
from rag_dedektifi.external import ExternalError
from rag_dedektifi.first_aid import fetch_source, write_corpus
from rag_dedektifi.fixes import FIXES, QUERY_FIXES, with_fixes, with_query_fixes
from rag_dedektifi.guided import investigate_from_list
from rag_dedektifi.hybrid import HybridSearch
from rag_dedektifi.lab import Lab, ShuffledLab
from rag_dedektifi.llm import LLMError, Ollama
from rag_dedektifi.projects import ProjectError, connect, load_project, open_search
from rag_dedektifi.report import score, to_json, to_markdown, verdict_name, verdict_text
from rag_dedektifi.stress import stress_repeated
from rag_dedektifi.text import ANALYZERS
from rag_dedektifi.wiki_eval import write_wiki_dataset

DEFAULT_DATASET = Path("data/ilk-yardim")
WIKI_DATASET = Path("data/turkce-rag-eval")
ENGINES = ("bm25", "anlamsal", "hibrit")
MEMORY = Path("deneyim")
MODEL_NAMES = ("minilm", "e5-small")


Builder = Callable[[Mapping[str, Passage]], Retriever]


def engine_builder(args: argparse.Namespace) -> tuple[str, Builder]:
    """Seçilen aramayı kuran işlevi, sonuç dosyasında kullanılacak adıyla birlikte verir."""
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


def make_lab(dataset: Dataset, args: argparse.Namespace, build: Builder, seed: int) -> Lab:
    """Ajan ve basit yöntemler için aynı deney ortamı. `test` bölümüne dokunmaz."""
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
                systems[key] = with_query_fixes(dataset.corpus, build(dataset.corpus), fixes)
            else:
                systems[key] = with_fixes(dataset.corpus, build, fixes)
        return systems[key]

    kind = ShuffledLab if getattr(args, "shuffled", False) else Lab
    return kind(dataset, system, "kesif", seed, experiments=args.experiments, fixes=allowed)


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
    for policy, explore in policies.items():
        for seed in range(args.seed, args.seed + args.repeats):
            lab = make_lab(dataset, args, build, seed)
            explore(lab, random.Random(seed))
            findings = rule_findings(lab)
            verdicts = [lab.verify(finding) for finding in findings]
            row = {"yontem": policy, "seed": seed, **score(verdicts), "arama": lab.spent}
            row["bulgular"] = [
                verdict_name(f) + ": " + verdict_text(f, v)
                for f, v in zip(findings, verdicts, strict=True)
            ]
            rows.append(row)
            print(json.dumps({k: v for k, v in row.items() if k != "bulgular"}), flush=True)
    output = Path("results") / f"basit-{args.dataset.name}-{name}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ayrıntı: {output}")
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
    if args.shortlist:
        run = investigate_from_list(lab, llm, on_step=show, memory=memory)
    else:
        run = investigate(lab, llm, args.steps, on_step=show, memory=memory)
    print(f"\nDurdu: {run.stop_reason}. Bulgular yeni denemelerle sınanıyor...", flush=True)
    verdicts = [lab.verify(finding) for finding in run.findings]
    details = {
        "veri_seti": args.dataset.name,
        "arama": name,
        "llm": llm_details,
        "seed": args.seed,
        "dusunme": args.think,
        "karisik_sonuc": args.shuffled,
        "listeli": args.shortlist,
        "hafiza": [f"{e.dataset}/{e.search}" for e in memory.experiences] if memory else [],
    }
    safe_model = re.sub(r"[^\w.-]+", "-", args.llm)  # Windows dosya adında ":" olamaz.
    output = (
        Path("results") / f"ajan-{args.dataset.name}-{name}-{safe_model}{'-think' * args.think}"
        f"{'-hafiza' * bool(args.memory)}{'-karisik' * args.shuffled}"
        f"{'-liste' * args.shortlist}-seed{args.seed}"
    )
    output.parent.mkdir(exist_ok=True)
    for suffix, text in (
        (".json", to_json(lab, run, verdicts, details)),
        (".md", to_markdown(lab, run, verdicts, details)),
    ):
        output.with_name(output.name + suffix).write_text(text, encoding="utf-8")
    for finding, verdict in zip(run.findings, verdicts, strict=True):
        print(f"- {' + '.join(finding.components)}: {verdict_text(finding, verdict)}")
    print(f"Puan: {json.dumps(score(verdicts))}")
    # Yalnızca deney seçimini ölçer: bulguları ajan değil, basit yöntemlerin kuralı yazar.
    print(f"Kurallı puan: {json.dumps(score([lab.verify(f) for f in rule_findings(lab)]))}")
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
    commands = parser.add_subparsers(dest="command", required=True)
    corpus = commands.add_parser("corpus", help="ilk yardım belgelerinden corpus.jsonl üretir")
    corpus.add_argument("--source", type=Path, help="belgelerin yerel kopyası (yoksa indirilir)")
    wiki = commands.add_parser("wiki", help="Vikipedi tabanlı ikinci veri setini indirir")
    wiki.add_argument("--dataset", type=Path, default=WIKI_DATASET)
    validate = commands.add_parser("validate", help="veri setini doğrular")
    review = commands.add_parser("review", help="onay listesini yazar")
    review.add_argument("--output", type=Path, default=Path("results/onay-listesi.md"))
    measure = commands.add_parser("evaluate", help="bir aramayı temiz sorularla ölçer")
    strain = commands.add_parser("stress", help="yazım bozulmalarına dayanıklılığı ölçer")
    strain.add_argument("--seed", type=int, default=1, help="ilk seed")
    strain.add_argument("--repeats", type=int, default=10, help="kaç farklı seed denensin")
    detective = commands.add_parser("agent", help="ajanı çalıştırır (Ollama gerekir)")
    detective.add_argument("--llm", required=True, help="Ollama modeli, örneğin gemma4:e4b")
    detective.add_argument("--think", action="store_true", help="modelin düşünme modunu açar")
    detective.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    detective.add_argument("--steps", type=int, default=25, help="en çok tur sayısı")
    detective.add_argument(
        "--shortlist", action="store_true", help="planlayıcının kısa listesinden seçtirir"
    )
    detective.add_argument("--no-memory", action="store_true", help="hafızasız çalıştırır")
    simple = commands.add_parser("baseline", help="rastgele, sabit ve UCB yöntemlerini çalıştırır")
    simple.add_argument("--repeats", type=int, default=5, help="kaç farklı seed denensin")
    for command in (detective, simple):
        command.add_argument("--seed", type=int, default=1)
        command.add_argument(
            "--shuffled",
            action="store_true",
            help="sınav: yönteme yanlış deneylerin sonucunu gösterir",
        )
        command.add_argument("--memory", type=Path, help="deneyim hafızası klasörü (önce: learn)")
        command.add_argument(
            "--experiments", type=int, default=15, help="bütçe: kaç tam deneye yetecek arama"
        )
    study = commands.add_parser("learn", help="bir sistemi ölçüp deneyim hafızasına ekler")
    study.add_argument("--memory", type=Path, default=MEMORY)
    study.set_defaults(experiments=0)  # öğrenme bütçe harcamaz
    for command, engine in (
        (measure, "bm25"),
        (strain, "bm25"),
        (detective, "anlamsal"),
        (simple, "anlamsal"),
        (study, "bm25"),
    ):
        command.add_argument("--engine", choices=ENGINES, default=engine)
        command.add_argument("--model", choices=MODEL_NAMES, default="e5-small")
        command.add_argument("--analyzer", choices=ANALYZERS, default="ilk5")
        command.add_argument("--project", type=Path, help="dış proje klasörü (önce: connect)")
        command.add_argument("--search", help="dış projenin arama biçimi (varsayılan: ilki)")
    link = commands.add_parser("connect", help="bir dış projeyi indirir ve sorularını hazırlar")
    link.add_argument("project", type=Path, help="örneğin projeler/turkish-regulation-rag")
    for command in (measure, strain):
        command.add_argument("--split", choices=SPLITS, default="kesif")
    for command in (corpus, validate, review, measure, strain, detective, simple, study):
        command.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args(argv)
    with ExitStack() as args.resources:
        try:
            return run(args)
        except (ExternalError, ProjectError, subprocess.CalledProcessError) as error:
            print(f"HATA {error}", file=sys.stderr)
            return 1


def run(args: argparse.Namespace) -> int:
    if getattr(args, "project", None):
        args.project = load_project(args.project)
        args.dataset = args.project.dataset
        # Bağlı projelerde ajan, ölçülmüş deneyim varsa onu kullanır (docs/yontem.md).
        if args.command == "agent" and not args.memory and not args.no_memory:
            args.memory = MEMORY if MEMORY.is_dir() else None
        if args.command != "connect":
            args.search = args.search or next(iter(args.project.searches))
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
    if args.command == "agent":
        return run_agent(dataset, args)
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
