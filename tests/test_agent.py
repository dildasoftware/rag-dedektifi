import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from rag_dedektifi.agent import investigate
from rag_dedektifi.baselines import rule_findings
from rag_dedektifi.cli import main
from rag_dedektifi.experience import Experience, Memory
from rag_dedektifi.lab import LabError, ShuffledLab
from rag_dedektifi.llm import CONTEXT_TOKENS, LLMError, Ollama, Reply
from rag_dedektifi.report import to_json, to_markdown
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
    run = investigate(lab, Chooser(len))
    assert run.stop_reason == "yapılabilecek deney kalmadı" and all(s.valid for s in run.steps)
    keys = [(e.components, e.fixes) for e in lab.experiments]
    assert len(keys) == len(set(keys)) == len(run.steps)
    assert not any(pair <= set(components) for components, _ in keys for pair in CONFLICTS)
    assert lab.spent <= budget
    assert run.findings == rule_findings(lab)


def test_report_shows_choices_and_verified_findings(make_lab):
    lab = make_lab()
    run = investigate(lab, Chooser())
    verdicts = [lab.verify(finding) for finding in run.findings]
    details = {"veri_seti": "v", "arama": "deneme", "llm": {"model": "sahte"}, "seed": 1}
    report = to_markdown(lab, run, verdicts, details)
    saved = json.loads(to_json(lab, run, verdicts, details))
    assert saved["harcanan_arama"] == lab.spent and len(saved["adimlar"]) == len(run.steps)
    assert saved["bulgular"] and all(f["sonuc"] in report for f in saved["bulgular"])


def test_only_allowed_fixes_are_offered(make_lab):
    model = Chooser()
    investigate(make_lab(fixes={"yazim_duzeltme": "sorguyu düzeltir"}), model)
    assert not any("hibrit" in text for options in model.lists for text in options)


def test_the_choice_of_the_model_is_what_runs(make_lab):
    def prefer_fix(options):
        return next((i for i, text in enumerate(options, 1) if "düzeltme:" in text), 1)

    lab = make_lab(budget=60)
    run = investigate(lab, Chooser(prefer_fix))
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
    run = investigate(lab, model)
    assert model.temperatures[:2] == [0.0, 0.8]
    assert [s.valid for s in run.steps[:3]] == [False, False, True]
    assert run.steps[2].action["siradaki_yeri"] == 1 and "planlayıcı" in run.steps[2].reason
    assert lab.experiments and not run.failed


def test_lost_model_keeps_the_work_done_so_far(make_lab):
    lab = make_lab()
    replies = iter([1, 1, LLMError("bağlantı koptu")])
    run = investigate(lab, Chooser(lambda options: next(replies)))
    assert run.failed and "bağlantı koptu" in run.stop_reason and len(lab.experiments) == 2


def test_memory_notes_appear_only_for_untried_options(make_lab):
    past = Experience("baska", "bm25", "kelime", 40, dict.fromkeys(COMPONENTS, 0.2), {})
    model = Chooser()
    investigate(make_lab(), model, memory=Memory([past]))
    assert all("önceki 1 sistemin 1" in text for text in model.lists[0])
    pairs = [t for options in model.lists for t in options if " + " in t and "|" not in t]
    assert pairs and not any("önceki" in text for text in pairs)


def test_shuffled_results_also_reach_the_list(make_lab):
    lab = make_lab(ShuffledLab, budget=60)
    run = investigate(lab, Chooser())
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


@pytest.fixture
def fake_ollama():
    """Gerçek HTTP isteği alan sahte Ollama."""
    replies, requests = [], []

    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, body):
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            tags = {"models": [{"name": "sahte:1b", "digest": "abc"}]}
            self.respond(200, tags if self.path == "/api/tags" else {"version": "1.2.3"})

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            requests.append(json.loads(body))
            if not replies:
                self.respond(500, {"error": "bellek yetmedi"})
                return
            content = json.dumps(replies.pop(0), ensure_ascii=False)
            answer = {"message": {"content": content}, "done_reason": "stop"}
            self.respond(200, answer | {"prompt_eval_count": len(body)})

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", replies, requests
    server.shutdown()
    server.server_close()


def test_ollama_errors_are_clear(fake_ollama):
    url, _, _ = fake_ollama
    with pytest.raises(LLMError, match="'yok:1b' yüklü değil. Yüklü olanlar: sahte:1b"):
        Ollama("yok:1b", 1, url).describe()
    with pytest.raises(LLMError, match="500.*bellek yetmedi"):
        Ollama("sahte:1b", 1, url)("s", "d", {}, 0)
    with pytest.raises(LLMError, match="ulaşılamadı"):
        Ollama("sahte:1b", 1, "http://127.0.0.1:1").describe()


def test_prompt_that_does_not_fit_is_an_error(fake_ollama):
    url, replies, _ = fake_ollama
    replies += [{}, {}]
    assert Ollama("sahte:1b", 1, url)("s", "d", {}, 0).prompt_tokens > 0
    with pytest.raises(LLMError, match="bağlamına sığmıyor"):
        Ollama("sahte:1b", 1, url)("s", "d" * CONTEXT_TOKENS, {}, 0)


def test_agent_command_end_to_end(fake_ollama, dataset, tmp_path, monkeypatch, capsys):
    url, replies, requests = fake_ollama
    answer = {"hipotez": "ş ğ ı", "gerekce": "g", "secim": 1}
    replies += [answer] * 50
    rows = {
        "corpus": [
            {"_id": p.id, "title": p.title, "text": p.text} for p in dataset.corpus.values()
        ],
        "queries": [
            {"_id": q.id, "text": q.text, "split": q.split, "status": q.status}
            for q in dataset.queries.values()
        ],
        "qrels/test": [
            {"query-id": q, "corpus-id": i, "score": 1}
            for q, ids in dataset.qrels.items()
            for i in ids
        ],
    }
    (tmp_path / "veri" / "qrels").mkdir(parents=True)
    for name, items in rows.items():
        text = "\n".join(json.dumps(item, ensure_ascii=False) for item in items)
        (tmp_path / "veri" / f"{name}.jsonl").write_text(text, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    command = ["agent", "--llm", "sahte:1b", "--engine", "bm25", "--analyzer", "basit"]
    command += ["--ollama-url", url]
    command += ["--dataset", "veri", "--experiments", "3"]
    assert main(command) == 0

    # Dosya adında Windows'un kabul etmediği ":" yok.
    report = tmp_path / "results" / "ajan-veri-bm25-basit-sahte-1b-b3-seed1.md"
    text = report.read_text(encoding="utf-8")
    assert "ş ğ ı" in text and "yapılabilecek deney kalmadı" in text
    saved = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
    assert saved["llm"] == {"model": "sahte:1b", "digest": "abc", "ollama": "1.2.3"}
    assert saved["deneyler"] and saved["harcanan_arama"] <= 12
    assert requests[0]["think"] is False and requests[0]["options"]["temperature"] == 0
    assert "t1" not in json.dumps(requests)  # test bölümü ajana hiç gösterilmez

    del replies[1:]  # model ikinci soruda çöker: rapor yazılır ama koşu karşılaştırmaya girmez
    assert main([*command, "--seed", "2"]) == 1
    assert "model hatası" in capsys.readouterr().out
    assert report.with_name(report.name.replace("seed1", "seed2")).exists()
    assert (
        main(["baseline", *command[3:7], *command[9:], "--methods", "ucb", "--repeats", "2"]) == 0
    )
    rows = [
        json.loads(line) for line in Path("results/kosular.jsonl").read_text("utf-8").splitlines()
    ]
    assert [(r["yontem"], r["seed"]) for r in rows] == [("ajan", 1), ("ucb", 1), ("ucb", 2)]
    assert main(["compare", "ajan", "ucb"]) == 0
    assert "3 deney: ajan - ucb" in capsys.readouterr().out
