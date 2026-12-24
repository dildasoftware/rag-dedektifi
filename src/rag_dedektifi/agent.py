"""Ajan döngüsü: durumu göster, modelden bir işlem iste, işlemi yap, sonucu duruma ekle.

Model yalnızca karar verir. Deneyleri `Lab` yapar, bütün sayıları o hesaplar.
"""

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field

from rag_dedektifi.fixes import FIXES
from rag_dedektifi.lab import MIN_EFFECT, Experiment, Finding, Lab, LabError
from rag_dedektifi.llm import Ask, LLMError, Reply
from rag_dedektifi.variations import COMPONENTS

MAX_INVALID = 3  # üst üste bu kadar geçersiz cevapta durulur
MAX_IDLE = 5  # üst üste bu kadar tur yeni bir şey denenmezse durulur

_TOOLS = {
    "bozulma_dene": "(bozulmalar) seçtiğin bozulmaları bütün sorulara birlikte uygular, "
    "kayıpları sayar",
    "duzeltme_dene": "(bozulmalar, duzeltmeler) aynı bozulmaları düzeltmeyle ve düzeltmesiz "
    "karşılaştırır; düzgün yazılmış soruların bozulup bozulmadığına da bakar",
    "hatalara_bak": "(deney_no) bir deneyde kaybedilen sorulardan örnek gösterir (bütçe harcamaz)",
    "ara": "(soru_id, metin) bir soruyu kendi yazdığın metinle arar, doğru cevabın sırasını "
    "verir (1 arama)",
    "bulgu_yaz": "(bozulmalar, duzeltmeler, aciklama) deneylerle desteklenen bir sonucu kaydeder "
    "(bütçe harcamaz); düzeltme önermiyorsan duzeltmeler boş liste olur",
    "bitir": "araştırmayı bitirir",
}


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


def system_message(lab: Lab) -> str:
    def lines(items: dict[str, str]) -> str:
        return "\n".join(f"- {name}: {text}" for name, text in items.items())

    fixes = {name: FIXES[name] for name in lab.allowed_fixes}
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
- Aynı deneyi tekrarlama. Arama bütçen ve tur sayın sınırlı.
- Bulgularını en geç son turlarda bulgu_yaz ile kaydet, sonra bitir.
- Cevabın bir JSON nesnesi: hipotez (neyi sınıyorsun, kısa bir Türkçe cümle), gerekce (neden bu işlem, kısa bir Türkçe cümle) ve islem (aşağıdaki işlemlerden biri, alanlarıyla).

BOZULMALAR
{lines({name: text for name, (_, text) in COMPONENTS.items()})}

DÜZELTMELER
{lines(fixes)}

İŞLEMLER
{lines(_TOOLS)}"""


def reply_schema(lab: Lab) -> dict:
    """Cevabın şeması. O an yapılamayacak işlemler hiç sunulmaz; model onlarda takılmaz."""
    components = {
        "type": "array",
        "items": {"type": "string", "enum": list(COMPONENTS)},
        "minItems": 1,
        "maxItems": 5,
    }
    fixes = {
        "type": "array",
        "items": {"type": "string", "enum": list(lab.allowed_fixes)},
        "maxItems": 3,
    }
    text = {"type": "string"}
    parameters = {
        "bozulma_dene": {"bozulmalar": components},
        "duzeltme_dene": {"bozulmalar": components, "duzeltmeler": {**fixes, "minItems": 1}},
        "hatalara_bak": {
            "deney_no": {"type": "integer", "enum": [e.number for e in lab.experiments]}
        },
        "ara": {"soru_id": text, "metin": text},
        "bulgu_yaz": {"bozulmalar": components, "duzeltmeler": fixes, "aciklama": text},
        "bitir": {},
    }
    if not lab.experiments:
        parameters = {name: parameters[name] for name in ("bozulma_dene", "duzeltme_dene")}
    elif lab.remaining == 0:
        parameters = {name: parameters[name] for name in ("hatalara_bak", "bulgu_yaz", "bitir")}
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


def _state(lab: Lab, run: Run, max_steps: int) -> str:
    size = len(lab.found)
    left = max_steps - len(run.steps)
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
    warning = "\nAz tur kaldı: bulgularını yaz ve bitir." if left <= 4 else ""
    return f"""KALAN: {left} tur, {lab.remaining} arama. Yeni bir bozulma deneyi en çok {size}, \
düzeltme deneyi en çok {2 * size + lab.query_count} arama harcar.{warning}

SİSTEM: Düzgün yazılmış {lab.query_count} sorunun {size} tanesinde doğru cevap ilk 5'te. \
Deneyler bu {size} soruyla yapılır.

DENEYLER
{experiments}

YAZDIĞIN BULGULAR
{findings}

SON TURLARIN
{recent}

SON İŞLEMİN SONUCU
{last}

Sıradaki tek işlemi seç."""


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
        return f"Bu deney zaten yapılmıştı: {result}" if repeated else result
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
        experiment = lab.find(action["bozulmalar"], action["duzeltmeler"])
        if experiment is None:
            raise LabError("bu bulgu için deney yok; önce aynı bozulma ve düzeltmeyi dene")
        finding = Finding(experiment.components, experiment.fixes, action["aciklama"].strip())
        known = {(f.components, f.fixes) for f in run.findings}
        if (finding.components, finding.fixes) in known:
            raise LabError("bu bulguyu zaten yazdın")
        run.findings.append(finding)
        return f"Bulgu kaydedildi: {_finding_name(finding)}"
    return "Araştırma bitti."


def investigate(
    lab: Lab, ask: Ask, max_steps: int = 25, on_step: Callable[[Step], None] = lambda step: None
) -> Run:
    run = Run()
    system = system_message(lab)
    invalid_in_a_row = idle_in_a_row = 0
    warned_empty = False
    while len(run.steps) < max_steps:
        try:
            reply = ask(system, _state(lab, run, max_steps), reply_schema(lab))
        except LLMError as error:
            # Buraya kadarki deneyler kaybolmasın: rapor yine yazılır.
            run.stop_reason, run.failed = f"model hatası: {error}", True
            return run
        hypothesis, reason, action, valid, idle = "", "", {}, True, False
        try:
            hypothesis, reason, action = _parse(reply)
            if action["arac"] == "bitir" and not run.findings and not warned_empty:
                warned_empty = True
                raise LabError("henüz bulgu yazmadın; yazacak bulgun yoksa yeniden bitir")
            experiments = len(lab.experiments)
            result = _execute(lab, run, action)
            is_experiment = action["arac"] in ("bozulma_dene", "duzeltme_dene")
            idle = any(action == earlier.action for earlier in run.steps) or (
                is_experiment and len(lab.experiments) == experiments
            )
        except LabError as error:
            idle = True
            result = f"İşlem yapılamadı: {error}"
        except (InvalidReply, KeyError, TypeError, AttributeError) as error:
            valid = False
            detail = error if isinstance(error, InvalidReply) else "işlemin alanları eksik"
            result = f"Cevabın geçersiz: {detail}"
        step = Step(len(run.steps) + 1, hypothesis, reason, action, result, valid, reply)
        run.steps.append(step)
        on_step(step)
        invalid_in_a_row = 0 if valid else invalid_in_a_row + 1
        idle_in_a_row = idle_in_a_row + 1 if idle or not valid else 0
        if invalid_in_a_row == MAX_INVALID:
            run.stop_reason = f"üst üste {MAX_INVALID} geçersiz cevap"
            return run
        if idle_in_a_row == MAX_IDLE:
            run.stop_reason = f"{MAX_IDLE} tur boyunca yeni bir şey denemedi"
            return run
        if valid and result == "Araştırma bitti.":
            run.stop_reason = "ajan bitirdi"
            return run
    run.stop_reason = "tur sınırı doldu"
    return run
