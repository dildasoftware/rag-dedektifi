"""Sorular bu depoda durur; yalnızca parçalar asistanın belgelerinden üretilir."""

from rag_dedektifi.first_aid import write_corpus


def yaz(kaynak, hedef):
    write_corpus(kaynak, hedef / "corpus.jsonl")
