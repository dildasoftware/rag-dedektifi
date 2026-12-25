import pytest

from rag_dedektifi.baselines import rule_findings
from rag_dedektifi.lab import Finding, FixEffect, Lab, LabError, ShuffledLab, Verdict
from rag_dedektifi.variations import COMPONENTS, CONFLICTS


def test_only_clean_hits_of_the_exploration_split_are_studied(make_lab):
    lab = make_lab()
    assert [q.id for q in lab.found] == ["s1", "s2", "s3", "s4"]
    assert lab.query_count == 5
    assert lab.spent == 0 and lab.budget == 15 * 4


def test_experiment_counts_losses_and_repeats_are_free(make_lab):
    lab = make_lab()
    # Büyük harf: Python'un lower() işlevi I ve İ harflerini Türkçeye uygun çevirmez.
    first = lab.run(["ascii", "buyuk_harf"])
    assert first.components == ("buyuk_harf", "ascii")  # seçilme sırası önemsiz
    assert first.total == 4 and first.changed == 4
    assert lab.spent == 4
    assert lab.run(["buyuk_harf", "ascii"]) is first
    assert lab.spent == 4


def test_fix_experiment_reports_gains_and_harm(make_lab):
    lab = make_lab()
    broken = lab.run(["ascii"])
    fixed = lab.run(["ascii"], ["yazim_duzeltme"])
    assert set(fixed.recovered) == set(broken.lost) - set(fixed.lost)
    assert fixed.newly_lost == () and fixed.clean_lost == ()
    # Bozuk, düzeltmeyle bozuk, düzeltmeyle temiz ve temizde zaten kayıp olan soru.
    assert lab.spent == 4 + 4 + 4 + 1


def test_fix_that_rescues_a_clean_miss_gets_credit(dataset):
    """Temizde kayıp soruyu kurtaran düzeltme, bunu puanında görmeli."""

    class Engine:
        def __init__(self, answers):
            self.answers = answers

        def search(self, query, limit=10):
            return [(self.answers.get(query, "yok"), 1.0)]

    base = {q.text: next(iter(dataset.qrels[q.id])) for q in dataset.queries.values()}
    base.pop("deprem çantası")

    def build(fixes):
        return Engine({**base, "deprem çantası": "sok"} if fixes else base)

    lab = Lab(dataset, build, "kesif", seed=1)
    assert lab.run(["buyuk_harf"], ["yazim_duzeltme"]).clean_gained == ("s5",)
    verdict = lab.verify(Finding(("buyuk_harf",), ("yazim_duzeltme",), ""), seeds=[5])
    assert verdict.fix == FixEffect(recovered=0, newly_lost=0, clean_gained=1, clean_lost=0)
    assert verdict.fix_works


def test_budget_is_checked_before_the_experiment_starts(make_lab):
    lab = make_lab(budget=6)
    lab.run(["ascii"])
    with pytest.raises(LabError, match="4 arama gerekiyor, 2 kaldı"):
        lab.run(["buyuk_harf"])
    assert lab.spent == 4 and len(lab.experiments) == 1


@pytest.mark.parametrize(
    ("components", "fixes", "message"),
    [
        ([], [], "en az bir bozulma"),
        (["yok"], [], "bilinmeyen bozulma: yok"),
        (["ascii"], ["yok"], "bilinmeyen düzeltme: yok"),
        (["buyuk_harf", "kucuk_harf"], [], "birlikte kullanılamaz"),
    ],
)
def test_impossible_experiments_are_refused(make_lab, components, fixes, message):
    lab = make_lab()
    with pytest.raises(LabError, match=message):
        lab.run(components, fixes)
    assert lab.spent == 0


def test_disallowed_fix_is_unknown(make_lab):
    with pytest.raises(LabError, match="hibrit"):
        make_lab(fixes={"yazim_duzeltme": "sorguyu düzeltir"}).run(["ascii"], ["hibrit"])


def test_free_text_costs_one_search_and_checks_the_query(make_lab):
    lab = make_lab()
    assert lab.try_text("s1", "yanık bölge") == 1
    assert lab.spent == 1
    for query_id, text in (("s5", "deprem"), ("t1", "yanık"), ("s1", " "), ("s1", "a" * 201)):
        with pytest.raises(LabError):
            lab.try_text(query_id, text)
    assert lab.spent == 1


def test_examples_show_the_corrupted_text(make_lab):
    lab = make_lab()
    experiment = lab.run(["ascii", "bosluk_eksik"])
    assert {row[0] for row in lab.examples(1)} == set(experiment.lost)
    with pytest.raises(LabError, match="deney bulunamadı"):
        lab.examples(2)


def test_verification_is_free_and_leaves_no_experiment_behind(make_lab):
    lab = make_lab()
    lab.run(["noktalamasiz"])
    spent = lab.spent
    verdict = lab.verify(Finding(("noktalamasiz",), (), ""), seeds=[7, 8])
    assert verdict.loss == 0 and not verdict.is_real
    assert lab.spent == spent and len(lab.experiments) == 1


def test_verdict_thresholds():
    verdict = Verdict(40, 4, {"ascii": 3, "gundelik": 1}, FixEffect(5, 2, 0, 1))
    assert verdict.is_real and verdict.unnecessary == ["gundelik"] and verdict.fix_works
    assert not Verdict(40, 3.9).is_real
    assert Verdict(40, 9).fix_works is None
    # Çok soru düzelten ama bir o kadarını bozan düzeltme işe yaramıyor sayılır.
    assert Verdict(40, 9, {}, FixEffect(8, 3, 0, 5)).fix_works is False


def test_verification_searches_do_not_make_later_experiments_free(make_lab):
    lab = make_lab()
    lab.verify(Finding(("ascii",), (), ""), seeds=[1])
    lab.run(["ascii"])
    assert lab.spent == 4


def test_shuffled_lab_shows_another_result_but_scores_the_real_one(make_lab):
    honest, lab = make_lab(), make_lab(ShuffledLab)
    options = [([name], fixes) for name in COMPONENTS for fixes in ([], ["yazim_duzeltme"])]
    for components, fixes in options:
        shown, truth = lab.run(components, fixes), honest.run(components, fixes)
        assert lab.measured[-1] == truth
        assert (shown.number, shown.components, shown.fixes) == (
            truth.number,
            truth.components,
            truth.fixes,
        )
        assert lab.spent == honest.spent  # yanıltma bütçeyi değiştirmez
    assert any(a.lost != b.lost for a, b in zip(lab.experiments, lab.measured, strict=True))
    assert rule_findings(lab) == rule_findings(honest)


def test_shuffled_names_never_keep_their_own_result(make_lab):
    swap = make_lab(ShuffledLab)._swap
    assert set(swap) >= set(COMPONENTS) and sorted(swap) == sorted(swap.values())
    assert all(name != other for name, other in swap.items())
    # Birlikte denenebilen her çiftin eşi de birlikte denenebilir.
    assert {frozenset(swap[n] for n in pair) for pair in CONFLICTS} == set(
        map(frozenset, CONFLICTS)
    )


def test_shuffled_examples_do_not_reveal_the_swap(make_lab):
    lab = make_lab(ShuffledLab)
    name = next(n for n in COMPONENTS if lab.run([n]).lost)
    number = lab.find([name], []).number
    assert all(rank is None or rank > 5 for _, _, rank in lab.examples(number))
