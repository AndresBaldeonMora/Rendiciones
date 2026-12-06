import re
from dataclasses import dataclass, field
from datetime import date

CATEGORIES = ("alimentacion", "transporte", "hospedaje")
DOC_PATTERN = re.compile(r"^[FBE]\d{3}-\d{1,8}$")
NOT_AUTHORIZED = {"", "no", "n", "0", "false", "-", "none", "ninguna"}
FIELD_LABELS = {
    "employee": "empleado",
    "date": "fecha",
    "category": "categoria",
    "amount": "monto",
    "doc": "comprobante",
}


@dataclass(frozen=True)
class Rule:
    code: str
    step: str
    effect: str
    name: dict
    check: dict
    ok: str
    bad: dict
    defaults: dict = field(default_factory=dict)


RULES = (
    Rule(
        "CAMPOS",
        "validate",
        "reject",
        {"es": "Campos completos", "en": "Required fields"},
        {
            "es": "Empleado, fecha, categoría, monto y comprobante no pueden estar vacíos.",
            "en": "Employee, date, category, amount and receipt cannot be empty.",
        },
        "Ana Quispe · F001-000200",
        {"es": "Empleado en blanco", "en": "Blank employee"},
    ),
    Rule(
        "FECHA",
        "validate",
        "reject",
        {"es": "Fecha admisible", "en": "Admissible date"},
        {
            "es": "La fecha no es futura ni supera el plazo en días.",
            "en": "The date is not in the future nor older than the limit.",
        },
        "2026-11-20",
        {"es": "2026-10-19 (45 días)", "en": "2026-10-19 (45 days)"},
        {"dias": 30},
    ),
    Rule(
        "TOPE",
        "rules",
        "divert",
        {"es": "Tope por categoría", "en": "Category cap"},
        {
            "es": "El monto no supera el tope: alimentación por día, transporte, "
            "hospedaje por noche.",
            "en": "Amount within cap: meals per day, transport, lodging per night.",
        },
        "transporte S/ 56,00",
        {"es": "alimentacion S/ 146,80", "en": "alimentacion S/ 146.80"},
        {"alimentacion": 120, "transporte": 80, "hospedaje": 350},
    ),
    Rule(
        "DUP",
        "rules",
        "reject",
        {"es": "Comprobante repetido", "en": "Duplicate receipt"},
        {
            "es": "El mismo comprobante no se rindió antes en el archivo.",
            "en": "The same receipt was not claimed earlier in the file.",
        },
        "F001-000231",
        {"es": "F001-000203 dos veces", "en": "F001-000203 twice"},
    ),
    Rule(
        "COMPROBANTE",
        "validate",
        "divert",
        {"es": "Formato de comprobante", "en": "Receipt format"},
        {
            "es": "Serie F, B o E con tres dígitos, guion y hasta ocho dígitos.",
            "en": "Series F, B or E with three digits, hyphen, up to eight digits.",
        },
        "F001-000231",
        {"es": "BOLETA 77", "en": "BOLETA 77"},
    ),
    Rule(
        "AUTORIZ",
        "rules",
        "divert",
        {"es": "Autorización", "en": "Authorisation"},
        {
            "es": "Montos mayores al umbral necesitan autorización.",
            "en": "Amounts above the threshold need authorisation.",
        },
        "S/ 1 400,00",
        {
            "es": "S/ 1 850,00 sin autorización",
            "en": "S/ 1 850.00 without authorisation",
        },
        {"monto": 1500},
    ),
    Rule(
        "CATEG",
        "validate",
        "divert",
        {"es": "Categoría reconocida", "en": "Known category"},
        {
            "es": "Solo alimentacion, transporte u hospedaje.",
            "en": "Only alimentacion, transporte or hospedaje.",
        },
        "hospedaje",
        {"es": "capacitacion", "en": "capacitacion"},
    ),
)
BY_CODE = {rule.code: rule for rule in RULES}


def default_thresholds():
    return {rule.code: dict(rule.defaults) for rule in RULES if rule.defaults}


def merge_thresholds(stored):
    merged = default_thresholds()
    for code, values in (stored or {}).items():
        if code in merged:
            merged[code].update({k: v for k, v in values.items() if k in merged[code]})
    return merged


def money(value):
    text = f"{float(value or 0):,.2f}"
    return "S/ " + text.replace(",", " ").replace(".", ",")


def parse_iso(text):
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def is_authorized(text):
    return str(text or "").strip().lower() not in NOT_AUTHORIZED


def missing_fields(record):
    out = []
    for key, label in FIELD_LABELS.items():
        value = record.get(key)
        if key == "amount":
            bad = value is None or value <= 0
        elif key == "date":
            bad = parse_iso(value) is None
        else:
            bad = value is None or str(value).strip() == ""
        if bad:
            out.append(label)
    return out


def _reason(code, **params):
    rule = BY_CODE[code]
    return {"code": code, "effect": rule.effect, "step": rule.step, "params": params}


def check_record(record, index, first_seen, thresholds, today):
    out = []
    missing = missing_fields(record)
    if missing:
        out.append(_reason("CAMPOS", fields=missing))
    when = parse_iso(record.get("date"))
    if when is not None:
        age = (today - when).days
        limit = thresholds["FECHA"]["dias"]
        if age < 0:
            out.append(_reason("FECHA", future=True))
        elif age > limit:
            out.append(_reason("FECHA", future=False, days=age, limit=limit))
    category = record.get("category") or ""
    known = category in CATEGORIES
    if category and not known:
        out.append(_reason("CATEG", category=category))
    doc = record.get("doc") or ""
    if doc and not DOC_PATTERN.match(doc):
        out.append(_reason("COMPROBANTE", doc=doc))
    if doc and first_seen.get(doc, index) < index:
        out.append(_reason("DUP", doc=doc))
    amount = record.get("amount")
    if known and amount is not None:
        cap = thresholds["TOPE"][category]
        if amount > cap:
            out.append(_reason("TOPE", amount=amount, category=category, cap=cap))
    if amount is not None:
        limit = thresholds["AUTORIZ"]["monto"]
        if amount > limit and not is_authorized(record.get("auth")):
            out.append(_reason("AUTORIZ", amount=amount, limit=limit))
    return out


def evaluate(records, thresholds, today):
    first_seen = {}
    for index, record in enumerate(records):
        doc = record.get("doc")
        if doc:
            first_seen.setdefault(doc, index)
    return [
        check_record(record, index, first_seen, thresholds, today)
        for index, record in enumerate(records)
    ]


def status_of(reasons):
    if any(reason["effect"] == "reject" for reason in reasons):
        return "rejected"
    return "diverted" if reasons else "approved"


MESSAGES = {
    "es": {
        "CAMPOS": lambda p: "Falta o no es válido: " + ", ".join(p["fields"]),
        "FECHA": lambda p: (
            "La fecha es futura"
            if p["future"]
            else f"Fecha de hace {p['days']} días; el plazo es {p['limit']}"
        ),
        "CATEG": lambda p: f"Categoría no reconocida: {p['category']}",
        "COMPROBANTE": lambda p: f"Comprobante con formato no válido: {p['doc']}",
        "DUP": lambda p: f"El comprobante {p['doc']} ya fue rendido",
        "TOPE": lambda p: (
            f"Monto de {money(p['amount'])} supera el tope de {p['category']}: {money(p['cap'])}"
        ),
        "AUTORIZ": lambda p: (
            f"Monto de {money(p['amount'])} supera {money(p['limit'])} sin autorización"
        ),
        "CLEAN": lambda p: "Datos ajustados: " + ", ".join(p["fields"]),
    },
    "en": {
        "CAMPOS": lambda p: "Missing or invalid: " + ", ".join(p["fields"]),
        "FECHA": lambda p: (
            "Date is in the future"
            if p["future"]
            else f"Dated {p['days']} days ago; the limit is {p['limit']}"
        ),
        "CATEG": lambda p: f"Unknown category: {p['category']}",
        "COMPROBANTE": lambda p: f"Invalid receipt format: {p['doc']}",
        "DUP": lambda p: f"Receipt {p['doc']} was already claimed",
        "TOPE": lambda p: (
            f"{money(p['amount'])} exceeds the {p['category']} cap of {money(p['cap'])}"
        ),
        "AUTORIZ": lambda p: (
            f"{money(p['amount'])} exceeds {money(p['limit'])} without authorisation"
        ),
        "CLEAN": lambda p: "Data adjusted: " + ", ".join(p["fields"]),
    },
}


def message(reason, lang):
    return MESSAGES[lang][reason["code"]](reason["params"])


def render_reasons(reasons, lang):
    return "; ".join(message(reason, lang) for reason in reasons)
