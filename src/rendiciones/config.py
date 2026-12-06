import os
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

MAX_ROWS = 2000
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_NOTE = 500
RUN_TTL_HOURS = 24
MAX_RUNS = 300
WHO = "revisor.demo"

STEP_IDS = ("read", "clean", "validate", "rules", "decide", "log", "export")
STEP_NAMES = {
    "es": (
        "Leer archivo",
        "Limpiar datos",
        "Validar campos",
        "Reglas de política",
        "Decidir",
        "Registrar",
        "Exportar",
    ),
    "en": (
        "Read file",
        "Clean data",
        "Validate fields",
        "Policy rules",
        "Decide",
        "Record",
        "Export",
    ),
}
REQUIRED_COLUMNS = ("id", "empleado", "fecha", "categoria", "monto", "comprobante")
OPTIONAL_COLUMNS = ("autorizacion",)
LIMA = timezone(timedelta(hours=-5))


def now():
    return datetime.now(UTC).astimezone(LIMA)


def today():
    raw = os.environ.get("RENDICIONES_TODAY")
    if raw:
        return date.fromisoformat(raw)
    return now().date()


def stamp():
    return now().replace(tzinfo=None).isoformat(timespec="seconds")


def db_path():
    return Path(os.environ.get("RENDICIONES_DB", "data/rendiciones.db"))


def pace():
    raw = os.environ.get("RENDICIONES_PACE")
    if raw is None or raw == "":
        return None
    return max(0.0, float(raw))


def lang_of(value):
    return "en" if value == "en" else "es"
