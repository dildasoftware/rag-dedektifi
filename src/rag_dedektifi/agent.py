"""Ajan döngüsü: durumu göster, modelden bir işlem iste, işlemi yap, sonucu duruma ekle.

Model yalnızca karar verir. Deneyleri `Lab` yapar, bütün sayıları o hesaplar.
"""

import json
import math
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from rag_dedektifi.experience import Memory
from rag_dedektifi.lab import MIN_EFFECT, Experiment, Finding, Lab, LabError
from rag_dedektifi.llm import Ask, LLMError, Reply
from rag_dedektifi.variations import COMPONENTS

MAX_INVALID = 3  # üst üste bu kadar geçersiz cevapta durulur
MAX_IDLE = 5  # üst üste bu kadar tur yeni bir şey denenmezse sonuç aşamasına geçilir
MAX_CLOSING = 6  # sonuç aşamasının en çok turu
RETRY_TEMPERATURE = 0.8  # takılan model aynı cevabı vermesin diye

_TOOLS = {
    "bozulma_dene": "(bozulmalar) seçtiğin bozulmaları bütün sorulara birlikte uygular, "
    "kayıpları sayar",
    "duzeltme_dene": "(bozulmalar, duzeltmeler) aynı bozulmaları düzeltmeyle ve düzeltmesiz "
    "karşılaştırır; düzgün yazılmış soruların bozulup bozulmadığına da bakar",
    "hatalara_bak": "(deney_no) bir deneyde kaybedilen sorulardan örnek gösterir (bütçe harcamaz)",
    "ara": "(soru_id, metin) bir soruyu kendi yazdığın metinle arar, doğru cevabın sırasını "
    "verir (1 arama)",
    "bulgu_yaz": "(deney_no, aciklama) bir deneyin gösterdiği önemli sonucu kaydeder "
    "(bütçe harcamaz)",
    "bitir": "araştırmayı bitirir",
}


_DONE = "Araştırma bitti."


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
    free_texts: list[tuple[str, str, int | None]] = field(default_factory=list)
    stop_reason: str = ""
    failed: bool = False  # modele ulaşılamadığı için yarıda kaldı


class InvalidReply(ValueError):
    """Modelin cevabı beklenen biçimde değil; mesajı modele geri gösterilir."""


def _shuffled(lab: Lab, names: Iterable[str]) -> list[str]:
    """Seçenekleri seed'e göre karıştırır: küçük modeller listenin başındakileri kayırıyor."""
    names = list(names)
    random.Random(f"{lab.seed}:sıra").shuffle(names)
    return names


def system_message(lab: Lab) -> str:
    def lines(items: dict[str, str]) -> str:
        return "\n".join(f"- {name}: {text}" for name, text in items.items())

    components = {name: COMPONENTS[name][1] for name in _shuffled(lab, COMPONENTS)}
    fixes = {name: lab.fixes[name] for name in _shuffled(lab, lab.allowed_fixes)}
    noise = math.ceil(MIN_EFFECT * len(lab.found))
    return f"""Sen RAG Dedektifi'sin: Türkçe bir arama sisteminin hatalarını deney yaparak \
araştıran bir ajansın.

GÖREV
Kullanıcılar sorularını her zaman düzgün yazmaz. Sistemin hangi yazım bozulmalarında doğru cevabı \
kaybettiğini bul, kaybın nedenini kontrollü deneylerle ayır ve işe yarayan bir düzeltme ara.

KURALLAR
- Her turda tek işlem seç. Önce sınanabilir bir hipotez kur, sonra onu sınayacak işlemi seç.
- Gerçek kullanıcılar bozulmaları çoğu zaman birlikte yapar; örneğin telefonda hızlı yazan biri \
aynı anda birkaçını yapar. Birlikte kayıp yaratan bozulmalarda, birini çıkarıp yeniden deneyerek \
asıl nedeni ayır.
- Bir düzeltmeyi yalnızca düzelttiği sorularla değil, bozduğu sorularla birlikte değerlendir.
- Soru sayısı az: iki deney arasında {noise} sorudan küçük fark rastlantı olabilir.
- Yalnızca deney sonuçlarına dayan. Yapmadığın deneyin sonucunu varsayma, sayı uydurma.
- Arama bütçen ve tur sayın sınırlı. Yapılmış bir deneyi yeniden seçmek tur kaybettirir.
- Hiç denenmeyen bir bozulma, kaçırılmış bir hata olabilir. Birkaç bozulmayı tek deneyde \
birleştirmek, yalnızca kayıp çıkarsa ayırmak bütçe kazandırır.
- Önemli bir kayıp ya da işe yarayan bir düzeltme görünce bulgu_yaz ile kaydet.
- Cevabın bir JSON nesnesi: hipotez (neyi sınıyorsun, kısa bir Türkçe cümle), \
gerekce (neden bu işlem, kısa bir Türkçe cümle) ve islem (aşağıdakilerden biri, alanlarıyla).

BOZULMALAR
{lines(components)}

DÜZELTMELER
{lines(fixes)}

İŞLEMLER
{lines(_TOOLS)}"""


def reply_schema(lab: Lab, run: Run, closing: bool = False) -> dict:
    """Cevabın şeması. O an yapılamayacak işlemler hiç sunulmaz; model onlarda takılmaz."""
    components = {
        "type": "array",
        "items": {"type": "string", "enum": _shuffled(lab, COMPONENTS)},
        "minItems": 1,
        "maxItems": 5,
    }
    fixes = {
        "type": "array",
        "items": {"type": "string", "enum": _shuffled(lab, lab.allowed_fixes)},
        "minItems": 1,
        "maxItems": 3,
    }
    text = {"type": "string"}
    written = {(f.components, f.fixes) for f in run.findings}
    unwritten = [
        e.number for e in lab.experiments if e.is_notable and (e.components, e.fixes) not in written
    ]
    number = {"type": "integer", "enum": [e.number for e in lab.experiments]}
    parameters = {
        "bozulma_dene": {"bozulmalar": components},
        "duzeltme_dene": {"bozulmalar": components, "duzeltmeler": fixes},
        "hatalara_bak": {"deney_no": number},
        "ara": {"soru_id": text, "metin": text},
        "bulgu_yaz": {"deney_no": {**number, "enum": unwritten}, "aciklama": text},
        "bitir": {},
    }
    if closing:
        parameters = {name: parameters[name] for name in ("bulgu_yaz", "bitir")}
    elif not lab.experiments:
        parameters = {name: parameters[name] for name in ("bozulma_dene", "duzeltme_dene")}
    elif lab.remaining == 0:
        parameters = {name: parameters[name] for name in ("hatalara_bak", "bulgu_yaz", "bitir")}
    if not unwritten:
        parameters.pop("bulgu_yaz", None)
    actions = [
        {
            "type": "object",
            "properties": {"arac": {"type": "string", "enum": [name]}, **fields},
            "required": ["arac", *fields],
            "additionalProperties": False,
        }
        for name, fields in parameters.items()
    ]
    return {
        "type": "object",
        "properties": {"hipotez": text, "gerekce": text, "islem": {"anyOf": actions}},
        "required": ["hipotez", "gerekce", "islem"],
        "additionalProperties": False,
    }


def _describe(experiment: Experiment) -> str:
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


def _state(lab: Lab, run: Run, left: int, closing: bool, memory: Memory | None = None) -> str:
    size = len(lab.found)
    experiments = "\n".join(_describe(e) for e in lab.experiments) or "(henüz yok)"
    findings = (
        "\n".join(f"- {_finding_name(f)}: {f.explanation}" for f in run.findings) or "(henüz yok)"
    )
    recent = (
        "\n".join(
            f"Tur {s.number}: {s.hypothesis} → {json.dumps(s.action, ensure_ascii=False)}"
            for s in run.steps[-5:]
            if s.valid
        )
        or "(henüz yok)"
    )
    last = run.steps[-1].result if run.steps else "(henüz işlem yapmadın)"
    untried = [name for name in _shuffled(lab, COMPONENTS) if name in lab.untried]
    untried_fixes = _shuffled(lab, lab.allowed_fixes)
    untried_fixes = [name for name in untried_fixes if name in lab.untried_fixes]
    untried_text = ", ".join(untried)
    untried_fixes_text = ", ".join(untried_fixes)
    if memory and memory.experiences:
        # Deneyim yalnızca burada görünür: seçenek denenince notu da kaybolur, ajan ona takılmaz.
        untried = memory.order_components(untried)
        untried_text = "\n".join(f"- {name}: {memory.component_note(name)}" for name in untried)
        untried_fixes_text = "\n".join(f"- {f}: {memory.fix_note(f)}" for f in untried_fixes)
        if untried or untried_fixes:
            untried_fixes_text += "\n(Notlar başka sistemlerden gelir; bu sistemde kanıt değildir.)"
    if closing:
        header = f"""ARAŞTIRMA AŞAMASI BİTTİ. Artık deney yapamazsın. Deneylerin gösterdiği en \
önemli sonuçları bulgu_yaz ile kaydet: her turda bir bulgu, en çok {left} tur. Sonra bitir."""
        request = "Sıradaki bulguyu yaz ya da bitir."
    else:
        header = f"""KALAN: {left} tur, {lab.remaining} arama. Yeni bir bozulma deneyi en çok \
{size}, düzeltme deneyi en çok {2 * size + lab.query_count} arama harcar."""
        request = "Sıradaki tek işlemi seç. DENEYLER listesindeki bir deneyi yeniden seçme."
    return f"""{header}

SİSTEM: Düzgün yazılmış {lab.query_count} sorunun {size} tanesinde doğru cevap ilk 5'te. \
Deneyler bu {size} soruyla yapılır.

DENEYLER
{experiments}

HİÇ DENENMEYEN BOZULMALAR
{untried_text or "(kalmadı)"}

HİÇ DENENMEYEN DÜZELTMELER
{untried_fixes_text or "(kalmadı)"}

YAZDIĞIN BULGULAR
{findings}

SON TURLARIN
{recent}

SON İŞLEMİN SONUCU
{last}

{request}"""


def _finding_name(finding: Finding) -> str:
    name = " + ".join(finding.components)
    return f"{name} | düzeltme: {' + '.join(finding.fixes)}" if finding.fixes else name


def _parse(reply: Reply) -> tuple[str, str, dict]:
    if reply.truncated:
        raise InvalidReply("cevabın yarıda kesildi; daha kısa yaz")
    try:
        data = json.loads(reply.text)
        hypothesis, reason, action = data["hipotez"], data["gerekce"], data["islem"]
        if action["arac"] not in _TOOLS:
            raise InvalidReply(f"bilinmeyen işlem: {action['arac']}")
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise InvalidReply("cevabın istenen JSON biçiminde değil") from error
    return str(hypothesis), str(reason), action


def _execute(lab: Lab, run: Run, action: dict) -> str:
    """İşlemi yapar ve sonucunu metin olarak verir."""
    tool = action["arac"]
    if tool in ("bozulma_dene", "duzeltme_dene"):
        fixes = action["duzeltmeler"] if tool == "duzeltme_dene" else []
        if tool == "duzeltme_dene" and not fixes:
            raise LabError("en az bir düzeltme seçilmeli")
        repeated = lab.find(action["bozulmalar"], fixes) is not None
        result = _describe(lab.run(action["bozulmalar"], fixes))
        if repeated:
            return f"Bu deney daha önce yapıldı, yeni bilgi vermedi. Başka bir deney seç: {result}"
        return result
    if tool == "hatalara_bak":
        rows = lab.examples(action["deney_no"])
        if not rows:
            return "Bu deneyde kayıp yok."
        return "\n".join(f"{i} (sıra {rank or '10+'}): {text}" for i, text, rank in rows)
    if tool == "ara":
        rank = lab.try_text(action["soru_id"], action["metin"])
        run.free_texts.append((action["soru_id"], action["metin"], rank))
        return f"{action['soru_id']}: doğru cevap {rank or '10+'}. sırada"
    if tool == "bulgu_yaz":
        experiment = lab.get(action["deney_no"])
        if not experiment.is_notable:
            raise LabError("bu deneyde bulgu sayılacak kadar büyük bir kayıp ya da kazanç yok")
        finding = Finding(experiment.components, experiment.fixes, action["aciklama"].strip())
        known = {(f.components, f.fixes) for f in run.findings}
        if (finding.components, finding.fixes) in known:
            raise LabError("bu bulguyu zaten yazdın")
        run.findings.append(finding)
        return f"Bulgu kaydedildi: {_finding_name(finding)}"
    return _DONE


def _take_step(
    lab: Lab, run: Run, reply: Reply, allowed: list[str], may_quit: bool
) -> tuple[Step, bool]:
    """Modelin cevabını uygular. İkinci değer, turun yeni bilgi getirip getirmediğidir."""
    hypothesis, reason, action, valid, useful = "", "", {}, True, False
    try:
        hypothesis, reason, action = _parse(reply)
        if action["arac"] not in allowed:
            raise LabError(f"bu aşamada yapılamaz: {action['arac']}")
        if action["arac"] == "bitir" and not run.findings and not may_quit:
            raise LabError("henüz bulgu yazmadın; yazacak bulgun yoksa yeniden bitir")
        experiments = len(lab.experiments)
        result = _execute(lab, run, action)
        repeated = any(action == earlier.action for earlier in run.steps)
        if action["arac"] in ("bozulma_dene", "duzeltme_dene"):
            repeated = len(lab.experiments) == experiments
        useful = not repeated
    except LabError as error:
        result = f"İşlem yapılamadı: {error}"
    except (InvalidReply, KeyError, TypeError, AttributeError) as error:
        valid = False
        detail = error if isinstance(error, InvalidReply) else "işlemin alanları eksik"
        result = f"Cevabın geçersiz: {detail}"
    step = Step(len(run.steps) + 1, hypothesis, reason, action, result, valid, reply)
    return step, useful


def investigate(
    lab: Lab,
    ask: Ask,
    max_steps: int = 25,
    on_step: Callable[[Step], None] = lambda step: None,
    memory: Memory | None = None,
) -> Run:
    """Önce araştırma, sonra yalnızca bulgu yazılan kısa bir sonuç aşaması yürütür."""
    run = Run()
    system = system_message(lab)

    def phase(limit: int, closing: bool) -> str:
        invalid = idle = 0
        asked_to_quit = False
        for turn in range(limit):
            schema = reply_schema(lab, run, closing)
            allowed = [
                choice["properties"]["arac"]["enum"][0]
                for choice in schema["properties"]["islem"]["anyOf"]
            ]
            state = _state(lab, run, limit - turn, closing, memory)
            reply = ask(system, state, schema, RETRY_TEMPERATURE if idle else 0.0)
            step, useful = _take_step(lab, run, reply, allowed, asked_to_quit)
            run.steps.append(step)
            on_step(step)
            invalid = 0 if step.valid else invalid + 1
            idle = 0 if useful else idle + 1
            if step.valid and step.action["arac"] == "bitir":
                if step.result == _DONE:
                    return "ajan bitirdi"
                asked_to_quit = True
            if invalid == MAX_INVALID:
                return f"üst üste {MAX_INVALID} geçersiz cevap"
            if idle == MAX_IDLE:
                return f"{MAX_IDLE} tur boyunca yeni bir şey denemedi"
        return "tur sınırı doldu"

    try:
        run.stop_reason = phase(max_steps, closing=False)
        if lab.experiments and run.stop_reason != "ajan bitirdi":
            run.stop_reason += f"; sonuç aşaması: {phase(MAX_CLOSING, closing=True)}"
    except LLMError as error:
        # Buraya kadarki deneyler kaybolmasın: rapor yine yazılır.
        run.stop_reason, run.failed = f"model hatası: {error}", True
    return run
