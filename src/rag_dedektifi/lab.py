"""Deney ortamı: bozulmaları ve düzeltmeleri dener, arama bütçesini tutar, bulguları doğrular.

Ajan da ileride karşılaştıracağımız basit yöntemler de aynı ortamı ve bütçeyi kullanır.
Bütün sayılar burada hesaplanır; dil modeli hiçbir ölçüme karışmaz.
"""

import random
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from statistics import mean

from rag_dedektifi.dataset import Dataset
from rag_dedektifi.evaluation import Retriever
from rag_dedektifi.failure import DEFAULT_K, first_relevant_rank
from rag_dedektifi.fixes import FIXES
from rag_dedektifi.variations import COMPONENTS, CONFLICTS, combine, known_words

VERIFY_SEEDS = range(1001, 1006)
MIN_LOSS = 0.10  # Bundan küçük kayıp, bu kadar küçük bir sette bulgu sayılmaz.
DEFAULT_EXPERIMENTS = 15  # Bütçe verilmezse bu kadar tam deneye yetecek arama.
MIN_EFFECT = 0.05  # Bir bozulmanın veya düzeltmenin "etkili" sayılması için gereken fark.


Search = tuple[tuple[str, ...], str, str]  # (düzeltmeler, soru kimliği, aranan metin)


class LabError(ValueError):
    """Yapılamayan deney; mesajı ajana gösterilir."""


@dataclass(frozen=True)
class Experiment:
    number: int
    components: tuple[str, ...]
    fixes: tuple[str, ...]
    total: int  # temiz yazımda bulunan soru sayısı; her deneyde aynı payda
    changed: int  # bozulmanın metnini gerçekten değiştirdiği soru sayısı
    lost: tuple[str, ...]
    # Yalnızca düzeltme deneylerinde dolu:
    recovered: tuple[str, ...] = ()  # düzeltmesiz kayıptı, şimdi bulunuyor
    newly_lost: tuple[str, ...] = ()  # düzeltmesiz bulunuyordu, şimdi kayıp
    clean_lost: tuple[str, ...] = ()  # düzgün yazılmış hali bile artık bulunamıyor
    clean_gained: tuple[str, ...] = ()  # düzgün yazılmış hali kayıptı, şimdi bulunuyor

    @property
    def is_notable(self) -> bool:
        """Bulgu olarak yazılacak kadar büyük mü? Ajan ve basit yöntemler için aynı kural."""
        if self.fixes:
            return self.net >= MIN_EFFECT * self.total
        return len(self.lost) >= MIN_LOSS * self.total

    @property
    def net(self) -> int:
        """Düzeltmenin net etkisi: kazanılan eksi kaybedilen sorular."""
        gained = len(self.recovered) + len(self.clean_gained)
        return gained - len(self.newly_lost) - len(self.clean_lost)


@dataclass(frozen=True)
class Finding:
    components: tuple[str, ...]
    fixes: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class FixEffect:
    """Bir düzeltmenin bozuk ve düzgün yazımdaki etkisi, soru ortalaması olarak."""

    recovered: float
    newly_lost: float
    clean_gained: float
    clean_lost: float

    @property
    def net(self) -> float:
        """Bozuk ve düzgün yazımdaki kazanç ve zarar eşit ağırlıkla toplanır."""
        return self.recovered - self.newly_lost + self.clean_gained - self.clean_lost


@dataclass(frozen=True)
class Verdict:
    """Bir bulgunun, ajanın görmediği seed'lerle bağımsız sınanması. Sayılar soru ortalaması."""

    total: int
    loss: float
    contributions: dict[str, float] = field(default_factory=dict)
    fix: "FixEffect | None" = None

    @property
    def is_real(self) -> bool:
        return self.loss >= MIN_LOSS * self.total

    @property
    def is_confirmed(self) -> bool:
        """Kayıp gerçek, her bozulma gerekli ve önerildiyse düzeltme işe yarıyor."""
        return self.is_real and not self.unnecessary and self.fix_works is not False

    @property
    def unnecessary(self) -> list[str]:
        return [c for c, gain in self.contributions.items() if gain < MIN_EFFECT * self.total]

    @property
    def fix_works(self) -> bool | None:
        return None if self.fix is None else self.fix.net >= MIN_EFFECT * self.total


class Lab:
    def __init__(
        self,
        dataset: Dataset,
        build_system: Callable[[Collection[str]], Retriever],
        split: str,
        seed: int,
        budget: int | None = None,
        experiments: int = DEFAULT_EXPERIMENTS,
        fixes: Mapping[str, str] = FIXES,
    ) -> None:
        self._dataset = dataset
        self._build_system = build_system
        self._systems: dict[tuple[str, ...], Retriever] = {}
        self._ranks: dict[Search, int | None] = {}
        self._vocabulary = known_words(dataset)
        self.seed = seed
        self.fixes = dict(fixes)  # bu sistemde denenebilen düzeltmeler ve açıklamaları
        self.allowed_fixes = tuple(fixes)
        self.spent = 0
        self.experiments: list[Experiment] = []
        queries = [
            q for q in dataset.queries.values() if q.split == split and q.status != "reddedildi"
        ]
        self.query_count = len(queries)
        # Temiz ölçüm her yöntem için ortaktır; bütçeden düşmez.
        self.found = [q for q in queries if self._is_found(self._rank((), q.id, q.text))]
        self._missed = [q for q in queries if q not in self.found]
        self._paid = set(self._ranks)  # yeniden sorulması bedelsiz aramalar
        if not self.found:
            raise LabError("temiz yazımda bulunan soru yok; araştırılacak bir şey kalmıyor")
        self.budget = experiments * len(self.found) if budget is None else budget

    @property
    def measured(self) -> list[Experiment]:
        """Deneylerin gerçek sonuçları; puanlama hep bunları kullanır."""
        return self.experiments

    @property
    def remaining(self) -> int:
        return self.budget - self.spent

    @staticmethod
    def _is_found(rank: int | None) -> bool:
        return rank is not None and rank <= DEFAULT_K

    def _rank(self, fixes: tuple[str, ...], query_id: str, text: str) -> int | None:
        key = (fixes, query_id, text)
        if key not in self._ranks:
            if fixes not in self._systems:
                self._systems[fixes] = self._build_system(fixes)
            ranking = [i for i, _ in self._systems[fixes].search(text, limit=10)]
            self._ranks[key] = first_relevant_rank(ranking, self._dataset.qrels[query_id])
        return self._ranks[key]

    def _corrupted(self, components: tuple[str, ...], seed: int) -> dict[str, str]:
        try:
            return {q.id: combine(q, components, self._vocabulary, seed) for q in self.found}
        except ValueError as error:
            raise LabError(str(error)) from error

    def _searches(self, fixes: tuple[str, ...], texts: Mapping[str, str]) -> set[Search]:
        """Bir deneyin gerektirdiği bütün aramalar."""
        searches: set[Search] = {((), i, text) for i, text in texts.items()}
        if fixes:
            clean = {q.id: q.text for q in [*self.found, *self._missed]}
            searches |= {(fixes, i, t) for by_id in (texts, clean) for i, t in by_id.items()}
        return searches

    def cost(self, components: Collection[str], fixes: Collection[str] = ()) -> int:
        """Deneyin bütçeden düşeceği arama sayısı; yapılamayacak bir bileşimse LabError."""
        components, fixes = self._names(components, fixes)
        return len(self._searches(fixes, self._corrupted(components, self.seed)) - self._paid)

    def is_open(self, components: Collection[str], fixes: Collection[str] = ()) -> bool:
        """Deney yapılmamış, yapılabilir ve kalan bütçeye sığıyor mu?"""
        try:
            affordable = self.cost(components, fixes) <= self.remaining
        except LabError:
            return False
        return affordable and self.find(components, fixes) is None

    def _charge(self, searches: Collection[Search]) -> None:
        """Daha önce yapılmamış aramaları bütçeden düşer; bütçe yetmezse hiç başlamaz."""
        cost = len(set(searches) - self._paid)
        if cost > self.remaining:
            raise LabError(f"bütçe yetmiyor: {cost} arama gerekiyor, {self.remaining} kaldı")
        self.spent += cost
        self._paid.update(searches)

    def _measure(
        self, components: tuple[str, ...], fixes: tuple[str, ...], seed: int, charge: bool
    ) -> Experiment:
        texts = self._corrupted(components, seed)
        clean = {q.id: q.text for q in self.found}
        missed = {q.id: q.text for q in self._missed}
        if charge:
            self._charge(self._searches(fixes, texts))

        def lost(system: tuple[str, ...], by_id: dict[str, str]) -> tuple[str, ...]:
            return tuple(
                i for i, text in by_id.items() if not self._is_found(self._rank(system, i, text))
            )

        before = lost((), texts)
        after = lost(fixes, texts) if fixes else before
        still_missed = lost(fixes, missed) if fixes else ()
        return Experiment(
            number=len(self.experiments) + 1,
            components=components,
            fixes=fixes,
            total=len(self.found),
            changed=sum(texts[i] != clean[i] for i in texts),
            lost=after,
            recovered=tuple(i for i in before if i not in after),
            newly_lost=tuple(i for i in after if i not in before),
            clean_lost=lost(fixes, clean) if fixes else (),
            clean_gained=tuple(i for i in missed if i not in still_missed) if fixes else (),
        )

    @property
    def untried_fixes(self) -> list[str]:
        tried = {name for e in self.experiments for name in e.fixes}
        return [name for name in self.allowed_fixes if name not in tried]

    @property
    def untried(self) -> list[str]:
        """Hiçbir deneyde kullanılmamış bozulmalar."""
        tried = {name for e in self.experiments for name in e.components}
        return [name for name in COMPONENTS if name not in tried]

    def _names(
        self, components: Collection[str], fixes: Collection[str]
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Adları denetler ve sabit sıraya koyar: aynı deney hep aynı adla kaydedilir."""
        if not components:
            raise LabError("en az bir bozulma seçilmeli")
        if unknown := set(components) - COMPONENTS.keys():
            raise LabError(f"bilinmeyen bozulma: {', '.join(sorted(unknown))}")
        if unknown := set(fixes) - set(self.allowed_fixes):
            raise LabError(f"bilinmeyen düzeltme: {', '.join(sorted(unknown))}")
        return (
            tuple(name for name in COMPONENTS if name in components),
            tuple(name for name in self.allowed_fixes if name in fixes),
        )

    def find(self, components: Collection[str], fixes: Collection[str]) -> Experiment | None:
        wanted = self._names(components, fixes)
        return next((e for e in self.experiments if (e.components, e.fixes) == wanted), None)

    def get(self, number: int) -> Experiment:
        if not 1 <= number <= len(self.experiments):
            raise LabError(f"deney bulunamadı: {number}")
        return self.experiments[number - 1]

    def run(self, components: Collection[str], fixes: Collection[str] = ()) -> Experiment:
        """Yeni deneyi yapar; aynısı yapıldıysa onu bedelsiz döndürür."""
        if existing := self.find(components, fixes):
            return existing
        experiment = self._measure(*self._names(components, fixes), self.seed, charge=True)
        self.experiments.append(experiment)
        return experiment

    def examples(self, number: int, limit: int = 8) -> list[tuple[str, str, int | None]]:
        """Bir deneyde kaybedilen soruların (kimlik, bozuk metin, sıra) örnekleri."""
        experiment = self.get(number)
        rows = []
        for query in self.found:
            if query.id in experiment.lost:
                text = combine(query, experiment.components, self._vocabulary, self.seed)
                rows.append((query.id, text, self._rank(experiment.fixes, query.id, text)))
        return rows[:limit]

    def try_text(self, query_id: str, text: str) -> int | None:
        """Serbest metinle tek arama. Anlamı denetlenmediği için hata sayılmaz."""
        if query_id not in {q.id for q in self.found}:
            raise LabError(f"soru bulunamadı veya temiz hali zaten kayıp: {query_id}")
        if not text.strip() or len(text) > 200:
            raise LabError("metin 1-200 karakter olmalı")
        self._charge([((), query_id, text)])
        return self._rank((), query_id, text)

    def verify(self, finding: Finding, seeds: Sequence[int] = VERIFY_SEEDS) -> Verdict:
        """Bulguyu yeni seed'lerle, bütçe dışında ölçer ve her bozulmanın payını ayırır."""
        components, fixes = self._names(finding.components, finding.fixes)

        def loss(chosen: tuple[str, ...]) -> float:
            if not chosen:
                return 0.0
            return mean(len(self._measure(chosen, (), s, charge=False).lost) for s in seeds)

        full = loss(components)
        contributions = {
            c: full - loss(tuple(other for other in components if other != c)) for c in components
        }
        if not fixes:
            return Verdict(len(self.found), full, contributions)
        runs = [self._measure(components, fixes, s, charge=False) for s in seeds]
        effect = FixEffect(
            recovered=mean(len(run.recovered) for run in runs),
            newly_lost=mean(len(run.newly_lost) for run in runs),
            clean_gained=mean(len(run.clean_gained) for run in runs),
            clean_lost=mean(len(run.clean_lost) for run in runs),
        )
        return Verdict(len(self.found), full, contributions, effect)


class ShuffledLab(Lab):
    """Yöntemin sonuçlara gerçekten bakıp bakmadığını sınar: ona yanlış deneyin sonucunu gösterir.

    Her bozulmanın ve düzeltmenin adı koşu boyunca sabit bir başkasıyla eşlenir. Seçilen deney
    gerçekten yapılır, bütçeden düşer ve `measured` içinde saklanır; gösterilen sonuç ise eşinin
    sonucudur. Yalnızca sınav içindir.
    """

    def __init__(self, *args, **options) -> None:
        super().__init__(*args, **options)
        self._real: list[Experiment] = []
        rng = random.Random(f"{self.seed}:karışık")
        pairs = [rng.sample(sorted(pair), 2) for pair in CONFLICTS]
        single = [name for name in COMPONENTS if not any(name in pair for pair in pairs)]
        # Birlikte kullanılamayan ikililer birbiriyle eşlenir; yapılabilen her deneyin eşi de
        # yapılabilir kalır.
        columns = [*zip(*pairs, strict=True), rng.sample(single, len(single))]
        columns.append(rng.sample(self.allowed_fixes, len(self.allowed_fixes)))
        self._swap = {
            name: column[(i + 1) % len(column)]
            for column in columns
            for i, name in enumerate(column)
        }

    @property
    def measured(self) -> list[Experiment]:
        return self._real

    def _source(self, experiment: Experiment) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Gösterilen sonucun gerçekte hangi deneyden geldiği."""
        swapped = (
            [self._swap[n] for n in names] for names in (experiment.components, experiment.fixes)
        )
        return self._names(*swapped)

    def run(self, components: Collection[str], fixes: Collection[str] = ()) -> Experiment:
        if existing := self.find(components, fixes):
            return existing
        real = self._measure(*self._names(components, fixes), self.seed, charge=True)
        shown = self._measure(*self._source(real), self.seed, charge=False)
        self._real.append(real)
        self.experiments.append(replace(shown, components=real.components, fixes=real.fixes))
        return self.experiments[-1]

    def examples(self, number: int, limit: int = 8) -> list[tuple[str, str, int | None]]:
        """Metin seçilen deneyden, sıra ise gösterilen sonucun geldiği deneydendir."""
        experiment = self.get(number)
        components, fixes = self._source(experiment)
        rows = []
        for query in self.found:
            if query.id in experiment.lost:
                text = combine(query, experiment.components, self._vocabulary, self.seed)
                source = combine(query, components, self._vocabulary, self.seed)
                rows.append((query.id, text, self._rank(fixes, query.id, source)))
        return rows[:limit]
