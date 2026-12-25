"""Ajan: kod yapılabilir deneylerden kısa bir liste çıkarır, dil modeli birini seçer.

Yapılmış, bütçeye sığmayan ya da birlikte kullanılamayan deneyler listeye hiç girmez. Bulguları
kod yazar; dil modelinden yalnızca hangi deneyin daha öğretici olacağına dair bir karar istenir.
"""

import json
import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from rag_dedektifi.baselines import rule_findings
from rag_dedektifi.experience import Memory
from rag_dedektifi.lab import MIN_EFFECT, MIN_LOSS, Experiment, Finding, Lab
from rag_dedektifi.llm import Ask, LLMError, Reply
from rag_dedektifi.planner import Candidate, Planner
from rag_dedektifi.variations import COMPONENTS

MAX_TRIES = 2  # geçersiz cevapta bir kez daha sorulur, sonra planlayıcının ilk önerisi yapılır
RETRY_TEMPERATURE = 0.8  # takılan model aynı cevabı vermesin diye


@dataclass(frozen=True)
class Step:
    number: int
    hypothesis: str
    reason: str
    action: dict
    result: str
    valid: bool
    reply: Reply


@dataclass
class Run:
    steps: list[Step] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    stop_reason: str = ""
    failed: bool = False  # modele ulaşılamadığı için yarıda kaldı


class InvalidReply(ValueError):
    """Modelin cevabı beklenen biçimde değil."""


def system_message(lab: Lab) -> str:
    total = len(lab.found)
    components = "\n".join(f"- {name}: {text}" for name, (_, text) in COMPONENTS.items())
    fixes = "\n".join(f"- {name}: {text}" for name, text in lab.fixes.items())
    return f"""Sen RAG Dedektifi'sin: Türkçe bir arama sisteminin yazım bozulmalarına \
dayanıklılığını deneylerle araştırıyorsun.

GÖREV
Her turda sana yapılabilecek deneylerin kısa bir listesi verilir. En çok yeni bilgi getirecek \
olanı seç. Araştırmanın sonunda şu iki tür sonuç sayılır:
- Belirgin kayıp: Bir bozulma {total} sorudan en az {math.ceil(MIN_LOSS * total)} tanesini \
kaybettiriyor. Birleşik bir bozulma ancak içindeki her bozulma kaybı artırıyorsa sayılır.
- İşe yarayan düzeltme: Belirgin kayıplı bir deneyde, kazandırdığı sorular bozduklarından en az \
{math.ceil(MIN_EFFECT * total)} fazla.

KURALLAR
- Bütçe sınırlı: Hem denenmemiş bozulmaları bulmaya hem de bulunan kayıpların düzeltmesini \
sınamaya yetmeli.
- Kaybı sıfır olan bir bozulmayı başkasına eklemek ya da düzeltmeye çalışmak çoğu zaman yeni \
bilgi vermez.
- Yalnızca gösterilen sonuçlara dayan, sayı uydurma.
- Cevabın bir JSON nesnesi: hipotez (neyi sınıyorsun, kısa bir Türkçe cümle), gerekce (neden bu \
deney, kısa bir Türkçe cümle) ve secim (listedeki numara).

BOZULMALAR
{components}

DÜZELTMELER
{fixes}"""


def reply_schema(count: int) -> dict:
    return {
        "type": "object",
        "properties": {
            "hipotez": {"type": "string"},
            "gerekce": {"type": "string"},
            "secim": {"type": "integer", "enum": list(range(1, count + 1))},
        },
        "required": ["hipotez", "gerekce", "secim"],
        "additionalProperties": False,
    }


def describe(experiment: Experiment) -> str:
    text = f"#{experiment.number} {' + '.join(experiment.components)}"
    if experiment.fixes:
        text += f" | düzeltme: {' + '.join(experiment.fixes)}"
    text += f" → {experiment.total} sorudan {len(experiment.lost)} kayıp"
    if experiment.changed < experiment.total:
        text += f" (yalnızca {experiment.changed} sorunun metni değişti)"
    if experiment.fixes:
        text += (
            f"; bozuk yazımda düzelen {len(experiment.recovered)}, "
            f"yeni kayıp {len(experiment.newly_lost)}; "
            f"düzgün yazımda kazanılan {len(experiment.clean_gained)}, "
            f"bozulan {len(experiment.clean_lost)}"
        )
    return text


def _option(lab: Lab, candidate: Candidate, memory: Memory | None) -> str:
    text = " + ".join(candidate.components)
    if candidate.fixes:
        text += f" | düzeltme: {' + '.join(candidate.fixes)}"
        if plain := lab.find(candidate.components, ()):
            text += f" (düzeltmesiz kayıp: {len(plain.lost)})"
    text += f" [{lab.cost(candidate.components, candidate.fixes)} arama]"
    if memory and memory.experiences:
        if candidate.fixes and candidate.arm in lab.untried_fixes:
            text += f" — {memory.fix_note(candidate.arm)}"
        elif candidate.components == (candidate.arm,) and not candidate.fixes:
            text += f" — {memory.component_note(candidate.arm)}"
    return text


def state_message(lab: Lab, options: Sequence[Candidate], memory: Memory | None) -> str:
    experiments = "\n".join(describe(e) for e in lab.experiments) or "(henüz yok)"
    listed = "\n".join(f"{i}. {_option(lab, c, memory)}" for i, c in enumerate(options, 1))
    note = ""
    if memory and memory.experiences:
        note = "\n(Önceki sistemlerden gelen notlar bu sistemde kanıt değildir.)"
    return f"""KALAN BÜTÇE: {lab.remaining} arama

YAPILAN DENEYLER
{experiments}

SEÇENEKLER
{listed}{note}

En çok yeni bilgi getirecek seçeneğin numarasını ver."""


def _parse(reply: Reply, count: int) -> tuple[str, str, int]:
    if reply.truncated:
        raise InvalidReply("cevap yarıda kesildi")
    try:
        data = json.loads(reply.text)
        hypothesis, reason, choice = str(data["hipotez"]), str(data["gerekce"]), data["secim"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise InvalidReply("cevap istenen JSON biçiminde değil") from error
    if type(choice) is not int or not 1 <= choice <= count:
        raise InvalidReply(f"listede olmayan seçim: {choice}")
    return hypothesis, reason, choice


def _choose(
    ask: Ask, system: str, state: str, count: int, run: Run, on_step: Callable[[Step], None]
) -> tuple[str, str, int, Reply] | None:
    """Modelin geçerli seçimi; denemeler bitince None."""
    for attempt in range(MAX_TRIES):
        reply = ask(system, state, reply_schema(count), RETRY_TEMPERATURE if attempt else 0.0)
        try:
            return *_parse(reply, count), reply
        except InvalidReply as error:
            result = f"Cevap geçersiz: {error}"
            run.steps.append(Step(len(run.steps) + 1, "", "", {}, result, False, reply))
            on_step(run.steps[-1])
    return None


def investigate(
    lab: Lab,
    ask: Ask,
    on_step: Callable[[Step], None] = lambda step: None,
    memory: Memory | None = None,
) -> Run:
    """Listede deney kalmayana, yani bütçe hiçbirine yetmeyene dek sürer."""
    run = Run()
    system = system_message(lab)
    rng = random.Random(lab.seed)
    planner = Planner(lab, rng, memory)
    try:
        while ranked := planner.shortlist():
            # Sıra karıştırılır: küçük modeller listenin başındakini kayırıyor.
            options = rng.sample(ranked, len(ranked))
            answer: tuple[str, str, int, Reply] | None
            if len(options) == 1:
                answer = ("", "tek seçenek kaldı, modele sorulmadı", 1, Reply(""))
            else:
                state = state_message(lab, options, memory)
                answer = _choose(ask, system, state, len(options), run, on_step)
            if answer is None:
                options = ranked
                answer = ("", "model geçerli seçim yapamadı, planlayıcı seçti", 1, Reply(""))
            hypothesis, reason, choice, reply = answer
            chosen = options[choice - 1]
            experiment = planner.run(chosen)
            action = {
                "secim": choice,
                "siradaki_yeri": ranked.index(chosen) + 1,  # planlayıcının puan sırası
                "secenek": len(options),
                "bozulmalar": list(experiment.components),
                "duzeltmeler": list(experiment.fixes),
            }
            run.steps.append(
                Step(
                    len(run.steps) + 1,
                    hypothesis,
                    reason,
                    action,
                    describe(experiment),
                    True,
                    reply,
                )
            )
            on_step(run.steps[-1])
        run.stop_reason = "yapılabilecek deney kalmadı"
    except LLMError as error:
        run.stop_reason, run.failed = f"model hatası: {error}", True
    run.findings = rule_findings(lab)
    return run
