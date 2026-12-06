import csv
import io
import math
import re
import unicodedata
from datetime import date, datetime

from openpyxl import load_workbook

from .config import MAX_ROWS, OPTIONAL_COLUMNS, REQUIRED_COLUMNS


class IntakeError(Exception):
    def __init__(self, code, message, **extra):
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


def fold(text):
    plain = unicodedata.normalize("NFKD", str(text))
    plain = "".join(ch for ch in plain if not unicodedata.combining(ch))
    return plain.strip().lower()


def parse_amount(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        number = float(value)
    else:
        text = fold(value).replace("s/", "").replace(" ", "").replace(" ", "")
        if not text:
            return None
        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        elif "," in text:
            text = text.replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            return None
    if not math.isfinite(number):
        return None
    return round(number, 2)


def parse_date(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value or "").strip()
    if not text:
        return ""
    for pattern, order in (
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", (0, 1, 2)),
        (r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", (2, 1, 0)),
    ):
        found = re.fullmatch(pattern, text)
        if found:
            parts = [int(found.group(i + 1)) for i in order]
            try:
                return date(parts[0], parts[1], parts[2]).isoformat()
            except ValueError:
                return text
    return text


def cell_text(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def clean_row(raw, position):
    changed = []
    ident = re.sub(r"[^\w.\-]", "-", cell_text(raw.get("id")))[:30] or f"fila-{position}"
    employee = " ".join(cell_text(raw.get("empleado")).split())
    category = fold(cell_text(raw.get("categoria")))
    doc = re.sub(r"\s+", "", cell_text(raw.get("comprobante"))).upper()
    when = parse_date(raw.get("fecha"))
    amount = parse_amount(raw.get("monto"))
    auth = cell_text(raw.get("autorizacion"))
    if when != cell_text(raw.get("fecha")):
        changed.append("fecha")
    if category != cell_text(raw.get("categoria")):
        changed.append("categoria")
    if doc != cell_text(raw.get("comprobante")):
        changed.append("comprobante")
    if employee != cell_text(raw.get("empleado")):
        changed.append("empleado")
    original = raw.get("monto")
    if amount is not None and not isinstance(original, int | float):
        changed.append("monto")
    record = {
        "id": ident,
        "employee": employee,
        "date": when,
        "category": category,
        "amount": amount,
        "doc": doc,
        "auth": auth,
    }
    return record, changed


def unique_ids(records, changed):
    seen = {}
    for record, notes in zip(records, changed, strict=True):
        base = record["id"]
        count = seen.get(base, 0) + 1
        seen[base] = count
        if count > 1:
            record["id"] = f"{base}-{count}"
            notes.append("id")


def decode(data):
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise IntakeError("bad_file", "El archivo no se pudo leer como texto.")


def rows_from_csv(data):
    text = decode(data)
    lines = text.splitlines()
    if not lines:
        raise IntakeError("empty_file", "El archivo está vacío.")
    delimiter = ";" if lines[0].count(";") > lines[0].count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    return list(reader)


def rows_from_xlsx(data):
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise IntakeError("bad_file", "El archivo Excel no se pudo abrir.") from exc
    try:
        sheet = book.worksheets[0] if book.worksheets else None
        if sheet is None:
            raise IntakeError("empty_file", "El archivo está vacío.")
        return [list(row) for row in sheet.iter_rows(values_only=True)]
    finally:
        book.close()


def read_table(data, filename):
    name = (filename or "").lower()
    if name.endswith(".xlsx"):
        rows = rows_from_xlsx(data)
    elif name.endswith(".csv"):
        rows = rows_from_csv(data)
    else:
        raise IntakeError("bad_type", "Solo se admiten archivos .csv y .xlsx.")
    rows = [row for row in rows if any(cell_text(cell) for cell in row)]
    if not rows:
        raise IntakeError("empty_file", "El archivo está vacío.")
    return rows


def parse_upload(data, filename):
    table = read_table(data, filename)
    header = [fold(cell_text(cell)) for cell in table[0]]
    missing = [column for column in REQUIRED_COLUMNS if column not in header]
    if missing:
        raise IntakeError(
            "missing_columns",
            "Faltan columnas: " + ", ".join(missing),
            missing=missing,
        )
    body = table[1:]
    if len(body) > MAX_ROWS:
        raise IntakeError(
            "too_many_rows",
            f"El archivo tiene {len(body)} filas; el máximo es {MAX_ROWS}.",
            rows=len(body),
            limit=MAX_ROWS,
        )
    if not body:
        raise IntakeError("empty_file", "El archivo no tiene filas de datos.")
    positions = {
        name: header.index(name)
        for name in (*REQUIRED_COLUMNS, *OPTIONAL_COLUMNS)
        if name in header
    }
    records, changed = [], []
    for number, row in enumerate(body, start=1):
        raw = {name: (row[pos] if pos < len(row) else None) for name, pos in positions.items()}
        record, notes = clean_row(raw, number)
        records.append(record)
        changed.append(notes)
    unique_ids(records, changed)
    return records, changed
