import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from rag_dedektifi.agent import investigate, reply_schema, system_message
from rag_dedektifi.cli import main
from rag_dedektifi.llm import CONTEXT_TOKENS, LLMError, Ollama, Reply
from rag_dedektifi.report import to_json, to_markdown


def act(tool, **fields):
    return {"hipotez": "h", "gerekce": "g", "islem": {"arac": tool, **fields}}


class Script:
    """Kararları önceden yazılmış sahte model. Gördüğü durumları saklar."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.states = []
        self.tools = []

    def __call__(self, system, state, schema):
        self.states.append(state)
        choices = schema["properties"]["islem"]["anyOf"]
        self.tools.append([choice["properties"]["arac"]["enum"][0] for choice in choices])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, Reply) else Reply(json.dumps(reply))


def test_agent_sees_results_and_verified_findings_are_reported(make_lab):
    lab = make_lab()
    script = Script(
        act("bozulma_dene", bozulmalar=["ascii"]),
        act("hatalara_bak", deney_no=1),
        act("duzeltme_dene", bozulmalar=["ascii"], duzeltmeler=["yazim_duzeltme"]),
        act("ara", soru_id="s1", metin="yanık soğutma"),
        act(
            "bulgu_yaz",
            bozulmalar=["ascii"],
            duzeltmeler=["yazim_duzeltme"],
            aciklama="Kayıp %99 azaldı",
        ),
        act("bitir"),
    )
    run = investigate(lab, script)
    assert run.stop_reason == "ajan bitirdi" and len(run.steps) == 6
    assert "#1 ascii → 4 sorudan" in script.states[1]
    assert "düzgün yazımda kazanılan 0, bozulan 0" in script.states[3]
    assert run.free_texts == [("s1", "yanık soğutma", 1)]

    verdicts = [lab.verify(f) for f in run.findings]
    details = {"veri_seti": "v", "arama": "deneme", "llm": {"model": "sahte"}, "seed": 1}
    report = to_markdown(lab, run, verdicts, details)
    assert "Ajanın yorumu (denetlenmedi): Kayıp %99 azaldı" in report
    assert "## İnsan onayı bekleyen sorgular" in report
    saved = json.loads(to_json(lab, run, verdicts, details))
    assert saved["harcanan_arama"] == lab.spent == 14
    assert saved["bulgular"][0]["sonuc"] in report


def test_finding_without_an_experiment_is_refused(make_lab):
    finding = act("bulgu_yaz", bozulmalar=["ascii"], duzeltmeler=[], aciklama="uydurma")
    run = investigate(make_lab(), Script(finding, act("bitir"), act("bitir")))
    assert run.findings == []
    assert "bu bulgu için deney yok" in run.steps[0].result
    assert "henüz bulgu yazmadın" in run.steps[1].result
    assert run.stop_reason == "ajan bitirdi"


def test_invalid_replies_are_explained_and_eventually_stop_the_run(make_lab):
    script = Script(
        Reply("{bozuk"),
        act("bozulma_dene"),  # alanı eksik
        act("bozulma_dene", bozulmalar=["ascii"]),  # geçerli cevap sayacı sıfırlar
        Reply("{}", truncated=True),
        act("roket_firlat"),
        Reply("[]"),
    )
    run = investigate(make_lab(), script)
    assert [step.valid for step in run.steps] == [False, False, True, False, False, False]
    assert "JSON biçiminde değil" in script.states[1]
    assert "yarıda kesildi" in script.states[4]
    assert run.stop_reason == "üst üste 3 geçersiz cevap"


def test_step_limit_and_repeat_notice(make_lab):
    same = act("bozulma_dene", bozulmalar=["ascii"])
    script = Script(same, same, same)
    run = investigate(make_lab(), script, max_steps=3)
    assert run.stop_reason == "tur sınırı doldu"
    assert run.steps[1].result.startswith("Bu deney zaten yapılmıştı")
    assert "Az tur kaldı" in script.states[0]


def test_only_possible_actions_are_offered(make_lab):
    script = Script(
        act("bozulma_dene", bozulmalar=["ascii"]),
        act("bulgu_yaz", bozulmalar=["ascii"], duzeltmeler=[], aciklama="a"),
        act("bitir"),
    )
    investigate(make_lab(budget=4), script)  # bütçe tek deneye yeter
    assert script.tools[0] == ["bozulma_dene", "duzeltme_dene"]
    assert script.tools[1] == ["hatalara_bak", "bulgu_yaz", "bitir"]


def test_work_is_kept_when_the_model_crashes(make_lab):
    lab = make_lab()
    finding = act("bulgu_yaz", bozulmalar=["ascii"], duzeltmeler=[], aciklama="a")
    script = Script(act("bozulma_dene", bozulmalar=["ascii"]), finding, LLMError("bellek yetmedi"))
    run = investigate(lab, script)
    assert run.failed and run.stop_reason == "model hatası: bellek yetmedi"
    assert len(run.steps) == 2 and len(run.findings) == 1


def test_agent_that_goes_in_circles_is_stopped(make_lab):
    lab = make_lab()
    first = act("bozulma_dene", bozulmalar=["ascii", "buyuk_harf"])
    again = act("bozulma_dene", bozulmalar=["buyuk_harf", "ascii"])  # aynı deney, başka sıra
    look = act("hatalara_bak", deney_no=1)
    impossible = act("hatalara_bak", deney_no=9)
    run = investigate(lab, Script(first, look, again, look, impossible, again, look))
    assert run.stop_reason == "5 tur boyunca yeni bir şey denemedi"
    assert len(run.steps) == 7


def test_prompt_and_schema_offer_only_allowed_fixes(make_lab):
    lab = make_lab(allowed_fixes=["yazim_duzeltme"])
    assert "hibrit" not in system_message(lab)
    assert "hibrit" not in json.dumps(reply_schema(lab))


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
        Ollama("sahte:1b", 1, url)("s", "d", {})
    with pytest.raises(LLMError, match="ulaşılamadı"):
        Ollama("sahte:1b", 1, "http://127.0.0.1:1").describe()


def test_prompt_that_does_not_fit_is_an_error(fake_ollama):
    url, replies, _ = fake_ollama
    replies += [{}, {}]
    assert Ollama("sahte:1b", 1, url)("s", "d", {}).prompt_tokens > 0
    with pytest.raises(LLMError, match="bağlamına sığmıyor"):
        Ollama("sahte:1b", 1, url)("s", "d" * CONTEXT_TOKENS, {})


def test_agent_command_end_to_end(fake_ollama, dataset, tmp_path, monkeypatch, capsys):
    url, replies, requests = fake_ollama
    replies += [
        act("bozulma_dene", bozulmalar=["harf_eksik"]),
        act("bulgu_yaz", bozulmalar=["harf_eksik"], duzeltmeler=[], aciklama="ş ğ ı"),
        act("bitir"),
    ]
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
    command = ["agent", "--llm", "sahte:1b", "--engine", "bm25", "--ollama-url", url]
    assert main([*command, "--dataset", "veri"]) == 0

    # Dosya adında Windows'un kabul etmediği ":" yok.
    report = tmp_path / "results" / "ajan-veri-bm25-ilk5-sahte-1b-seed1.md"
    assert "ş ğ ı" in report.read_text(encoding="utf-8")
    saved = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
    assert saved["llm"] == {"model": "sahte:1b", "digest": "abc", "ollama": "1.2.3"}
    assert requests[0]["think"] is False and requests[0]["options"]["temperature"] == 0
    assert "t1" not in json.dumps(requests)  # test bölümü ajana hiç gösterilmez
    assert main([*command, "--dataset", "veri", "--seed", "2"]) == 1
    assert "model hatası" in capsys.readouterr().out
    assert report.with_name(report.name.replace("seed1", "seed2")).exists()
