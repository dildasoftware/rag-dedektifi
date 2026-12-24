"""Komut satırı: corpus, validate, review, evaluate."""

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from rag_dedektifi.bm25 import BM25
from rag_dedektifi.dataset import SPLITS, Dataset, DatasetError, load_dataset
from rag_dedektifi.evaluation import evaluate
from rag_dedektifi.first_aid import fetch_source, write_corpus
from rag_dedektifi.text import ANALYZERS

DEFAULT_DATASET = Path("data/ilk-yardim")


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
    validate = commands.add_parser("validate", help="veri setini doğrular")
    review = commands.add_parser("review", help="onay listesini yazar")
    review.add_argument("--output", type=Path, default=Path("results/onay-listesi.md"))
    measure = commands.add_parser("evaluate", help="BM25 aramasını ölçer")
    measure.add_argument("--analyzer", choices=ANALYZERS, default="katlama")
    measure.add_argument("--split", choices=SPLITS, default="kesif")
    for command in (corpus, validate, review, measure):
        command.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args(argv)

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
    if args.command == "evaluate":
        report = evaluate(dataset, BM25(dataset.corpus, ANALYZERS[args.analyzer]), args.split)
        output = Path("results") / f"bm25-{args.analyzer}-{args.split}.json"
        output.parent.mkdir(exist_ok=True)
        content = {"arama": "bm25", "metin_isleme": args.analyzer, **report}
        output.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
        note = " (geçici: insan onayı olmayan sorular var)" if report["gecici"] else ""
        print(f"BM25 / {args.analyzer} / {args.split}: {report['soru_sayisi']} soru{note}")
        for name, value in report["metrikler"].items():
            print(f"  {name:10} {value:.3f}")
        print(f"Ayrıntı: {output}")
        return 0
    queries = dataset.queries.values()
    print(f"Geçerli: {len(dataset.corpus)} parça, {len(queries)} soru")
    print("Bölüm:", dict(Counter(query.split for query in queries)))
    print("Durum:", dict(Counter(query.status for query in queries)))
    return 0
