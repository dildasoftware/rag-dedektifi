import random

import pytest

from rag_dedektifi.agent import Run, investigate, reply_schema
from rag_dedektifi.baselines import stepwise_policy, ucb_policy
from rag_dedektifi.experience import LEARN_SEEDS, Experience, Memory, learn, save
from rag_dedektifi.lab import VERIFY_SEEDS
from rag_dedektifi.llm import Reply
from rag_dedektifi.variations import COMPONENTS


def past(dataset, kind="kelime", losses=None, fixes=None):
    return Experience(
        dataset, "bm25", kind, 40, dict.fromkeys(COMPONENTS, 0) | (losses or {}), fixes or {}
    )


def test_learning_measures_everything_but_stores_no_text(make_lab, dataset, tmp_path):
    lab = make_lab()
    experience = learn(lab, "ornek", "bm25", "kelime")
    assert experience.losses.keys() == COMPONENTS.keys()
    assert experience.losses["ascii"] > 0 and experience.losses["noktalamasiz"] == 0
    assert experience.fixes["ascii"]["ascii_katlama"] > 0 and "noktalamasiz" not in experience.fixes
    assert lab.spent == 0 and not lab.experiments
    text = save(experience, tmp_path).read_text(encoding="utf-8")
    assert not any(q.text in text for q in dataset.queries.values())
    assert not any(p.text in text for p in dataset.corpus.values())
    assert Memory.load(tmp_path, "baska", "kelime").experiences == [experience]


def test_learning_and_verification_never_share_a_seed():
    assert set(LEARN_SEEDS).isdisjoint(VERIFY_SEEDS)


def test_target_never_sees_its_own_dataset_and_prefers_its_kind(tmp_path):
    for row in (past("hedef"), past("a"), past("b", "anlamsal")):
        save(row, tmp_path)

    def seen(target, kind):
        return [e.dataset for e in Memory.load(tmp_path, target, kind).experiences]

    assert seen("hedef", "kelime") == ["a"]
    assert seen("hedef", "anlamsal") == ["b"]
    assert seen("hedef", "hibrit") == ["a", "b"]  # aynı türden deneyim yoksa hepsi


def test_memory_orders_and_describes_past_results():
    memory = Memory(
        [
            past("a", losses={"ascii": 0.3, "gundelik": 0.04}, fixes={"ascii": {"x": 0.3, "y": 0}}),
            past(
                "b", losses={"ascii": 0.1, "komsu_tus": 0.3}, fixes={"ascii": {"x": 0.1, "y": -1}}
            ),
        ]
    )
    assert memory.order_components(COMPONENTS)[:3] == ["ascii", "komsu_tus", "gundelik"]
    assert memory.order_fixes("ascii", ["y", "z", "x"]) == ["x", "z", "y"]
    assert memory.component_note("ascii") == "önceki 2 sistemin 2 tanesinde belirgin kayıp"
    assert memory.component_note("gundelik") == "önceki 2 sistemin 0 tanesinde belirgin kayıp"
    assert memory.fix_note("x").endswith("işe yaradığı bozulmalar: ascii (2/2 sistem)")
    assert memory.fix_note("y") == "önceki sistemlerde işe yaradığı görülmedi"


def test_memory_only_changes_the_order_of_the_stepwise_policy(make_lab):
    memory = Memory([past("a", losses={"ascii": 0.5}, fixes={"ascii": {"ascii_katlama": 0.5}})])
    plain, guided = make_lab(budget=1000), make_lab(budget=1000)
    stepwise_policy(plain, random.Random(1))
    stepwise_policy(guided, random.Random(1), memory)
    assert guided.experiments[0].components == ("ascii",)
    assert guided.experiments[1].fixes == ("ascii_katlama",)
    tested = [{e.components for e in lab.experiments} for lab in (plain, guided)]
    assert tested[0] == tested[1]


def test_memory_only_orders_the_first_round_of_ucb(make_lab):
    memory = Memory([past("a", losses={"ascii": 0.5, "gundelik": 0.2})])
    plain, guided = make_lab(budget=1000), make_lab(budget=1000)
    ucb_policy(plain, random.Random(1))
    ucb_policy(guided, random.Random(1), memory)
    first = [e.components for e in guided.experiments[: len(COMPONENTS)]]
    assert first[:2] == [("ascii",), ("gundelik",)]
    assert sorted(first) == sorted(e.components for e in plain.experiments[: len(COMPONENTS)])


def _states(lab, memory=None):
    """Ajan sırayla ascii'yi dener, düzeltir ve bitirir; her turda ona gösterilen metni verir."""
    actions = [
        '{"arac":"bozulma_dene","bozulmalar":["ascii"]}',
        '{"arac":"duzeltme_dene","bozulmalar":["ascii"],"duzeltmeler":["yazim_duzeltme"]}',
        '{"arac":"bitir"}',
        '{"arac":"bitir"}',
    ]
    seen = []

    def ask(system, state, schema, temperature):
        seen.append(system + state)
        return Reply(f'{{"hipotez":"h","gerekce":"g","islem":{actions[len(seen) - 1]}}}')

    investigate(lab, ask, memory=memory)
    return seen


def test_experience_disappears_once_an_option_is_tried(make_lab):
    fixes = {"ascii": {"yazim_duzeltme": 0.3}}
    states = _states(make_lab(), Memory([past("gizli-ad", losses={"ascii": 0.3}, fixes=fixes)]))
    note, fix_note = "- ascii: önceki 1 sistemin 1", "- yazim_duzeltme: önceki sistemlerde işe"
    assert [note in s for s in states[:3]] == [True, False, False]
    assert [fix_note in s for s in states[:3]] == [True, True, False]
    assert "kanıt değildir" in states[0] and not any("gizli-ad" in s for s in states)


def test_without_experience_the_agent_sees_exactly_the_same_text(make_lab):
    assert _states(make_lab()) == _states(make_lab(), Memory([]))


def test_losses_too_small_to_matter_cannot_become_findings(make_lab):
    lab = make_lab()
    lab.run(["noktalamasiz"])
    tools = [
        choice["properties"]["arac"]["enum"][0]
        for choice in reply_schema(lab, Run())["properties"]["islem"]["anyOf"]
    ]
    assert "bulgu_yaz" not in tools
    lab.run(["ascii"])
    schema = reply_schema(lab, Run())["properties"]["islem"]["anyOf"]
    write = next(
        c["properties"] for c in schema if c["properties"]["arac"]["enum"] == ["bulgu_yaz"]
    )
    assert write["deney_no"]["enum"] == [2]
    forced = (
        '{"hipotez":"h","gerekce":"g","islem":{"arac":"bulgu_yaz","deney_no":1,"aciklama":"x"}}'
    )
    quit_now = '{"hipotez":"h","gerekce":"g","islem":{"arac":"bitir"}}'
    replies = iter([forced, quit_now, quit_now])
    run = investigate(lab, lambda *_: Reply(next(replies)))
    assert not run.findings and "bulgu sayılacak kadar" in run.steps[0].result


@pytest.mark.parametrize("budget", [5, 9])
def test_stepwise_policy_uses_what_is_left_of_a_small_budget(make_lab, budget):
    lab = make_lab(budget=budget)
    stepwise_policy(lab, random.Random(2))
    assert 0 < lab.spent <= budget
