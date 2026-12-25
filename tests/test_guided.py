import json

import pytest

from rag_dedektifi.baselines import rule_findings
from rag_dedektifi.experience import Experience, Memory
from rag_dedektifi.guided import investigate_from_list
from rag_dedektifi.lab import LabError, ShuffledLab
from rag_dedektifi.llm import LLMError, Reply
from rag_dedektifi.variations import COMPONENTS, CONFLICTS


class Chooser:
    """Seçimini `pick` ile yapan sahte model; gördüğü listeleri saklar."""

    def __init__(self, pick=lambda options: 1):
        self.pick = pick
        self.lists = []
        self.temperatures = []

    def __call__(self, system, state, schema, temperature):
        section = state.split("SEÇENEKLER\n")[1].split("\n\n")[0]
        options = [line for line in section.splitlines() if line[0].isdigit()]
        assert schema["properties"]["secim"]["enum"] == list(range(1, len(options) + 1))
        self.lists.append(options)
        self.temperatures.append(temperature)
        choice = self.pick(options)
        if isinstance(choice, Exception):
            raise choice
        if isinstance(choice, Reply):
            return choice
        return Reply(json.dumps({"hipotez": "h", "gerekce": "g", "secim": choice}))


@pytest.mark.parametrize("budget", [5, 40, 200])
def test_every_option_is_new_possible_and_affordable(make_lab, budget):
    lab = make_lab(budget=budget)
    run = investigate_from_list(lab, Chooser(len))
    assert run.stop_reason == "yapılabilecek deney kalmadı" and all(s.valid for s in run.steps)
    keys = [(e.components, e.fixes) for e in lab.experiments]
    assert len(keys) == len(set(keys)) == len(run.steps)
    assert not any(pair <= set(components) for components, _ in keys for pair in CONFLICTS)
    assert lab.spent <= budget
    assert run.findings == rule_findings(lab)


def test_the_choice_of_the_model_is_what_runs(make_lab):
    def prefer_fix(options):
        return next((i for i, text in enumerate(options, 1) if "düzeltme:" in text), 1)

    lab = make_lab(budget=60)
    run = investigate_from_list(lab, Chooser(prefer_fix))
    assert not lab.experiments[0].fixes and lab.experiments[1].fixes
    for step, experiment in zip(run.steps, lab.experiments, strict=True):
        assert step.action["bozulmalar"] == list(experiment.components)
        assert step.action["duzeltmeler"] == list(experiment.fixes)


@pytest.mark.parametrize(
    "bad",
    [
        Reply("json değil"),
        Reply("[]"),
        Reply('{"hipotez": "h", "gerekce": "g"}'),
        Reply('{"hipotez": "h", "gerekce": "g", "secim": 99}'),
        Reply('{"hipotez": "h", "gerekce": "g", "secim": true}'),
        Reply('{"hipotez": "h", "gerekce": "g", "secim": 1}', truncated=True),
    ],
)
def test_invalid_replies_fall_back_to_the_planner(make_lab, bad):
    lab = make_lab(budget=12)
    model = Chooser(lambda options: bad)
    run = investigate_from_list(lab, model)
    assert model.temperatures[:2] == [0.0, 0.8]
    assert [s.valid for s in run.steps[:3]] == [False, False, True]
    assert run.steps[2].action["siradaki_yeri"] == 1 and "planlayıcı" in run.steps[2].reason
    assert lab.experiments and not run.failed


def test_lost_model_keeps_the_work_done_so_far(make_lab):
    lab = make_lab()
    replies = iter([1, 1, LLMError("bağlantı koptu")])
    run = investigate_from_list(lab, Chooser(lambda options: next(replies)))
    assert run.failed and "bağlantı koptu" in run.stop_reason and len(lab.experiments) == 2


def test_memory_notes_appear_only_for_untried_options(make_lab):
    past = Experience("baska", "bm25", "kelime", 40, dict.fromkeys(COMPONENTS, 0.2), {})
    model = Chooser()
    investigate_from_list(make_lab(), model, memory=Memory([past]))
    assert all("önceki 1 sistemin 1" in text for text in model.lists[0])
    pairs = [t for options in model.lists for t in options if " + " in t and "|" not in t]
    assert pairs and not any("önceki" in text for text in pairs)


def test_shuffled_results_also_reach_the_list(make_lab):
    lab = make_lab(ShuffledLab, budget=60)
    run = investigate_from_list(lab, Chooser())
    assert run.findings == rule_findings(lab) and len(lab.measured) == len(run.steps)


def test_cost_matches_what_the_budget_loses(make_lab):
    lab = make_lab()
    for components, fixes in ((["ascii"], []), (["ascii"], ["yazim_duzeltme"]), (["ascii"], [])):
        cost, before = lab.cost(components, fixes), lab.spent
        lab.run(components, fixes)
        assert lab.spent - before == cost
    assert not lab.is_open(["ascii"]) and not lab.is_open(["ascii", "kismi_ascii"])
    with pytest.raises(LabError):
        lab.cost(["yok"])
