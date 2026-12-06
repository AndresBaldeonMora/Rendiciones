import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from .service import STATUS_LABEL

HEADINGS = {
    "es": {
        "sheet": ("Resultados", "Resumen", "Registro"),
        "cols": (
            "ID",
            "Empleado",
            "Fecha",
            "Categoría",
            "Monto",
            "Comprobante",
            "Autorización",
            "Estado",
            "Motivos",
        ),
        "summary": (
            ("Rendiciones", "total"),
            ("Aprobadas", "approved"),
            ("Derivadas", "diverted"),
            ("Rechazadas", "rejected"),
            ("Monto aprobado (S/)", "approved_amount"),
        ),
        "log": ("Hora", "Paso", "Registro", "Resultado", "Detalle"),
    },
    "en": {
        "sheet": ("Results", "Summary", "Log"),
        "cols": (
            "ID",
            "Employee",
            "Date",
            "Category",
            "Amount",
            "Receipt",
            "Authorisation",
            "Status",
            "Reasons",
        ),
        "summary": (
            ("Claims", "total"),
            ("Approved", "approved"),
            ("Diverted", "diverted"),
            ("Rejected", "rejected"),
            ("Approved amount (S/)", "approved_amount"),
        ),
        "log": ("Time", "Step", "Record", "Outcome", "Detail"),
    },
}
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def safe_text(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_START) else text


def put(sheet, row, column, value):
    cell = sheet.cell(row=row, column=column)
    cell.value = value
    if isinstance(value, str):
        cell.data_type = "s"
    return cell


def bold_header(sheet, values):
    for column, value in enumerate(values, start=1):
        put(sheet, 1, column, value).font = Font(bold=True)
    sheet.freeze_panes = "A2"


def fit_widths(sheet, widths):
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width


def workbook_bytes(records, summary, events, lang):
    text = HEADINGS[lang]
    book = Workbook()
    results = book.active
    results.title = text["sheet"][0]
    bold_header(results, text["cols"])
    for number, record in enumerate(records, start=2):
        reasons = "; ".join(r["message"] for r in record["reasons"])
        values = (
            record["id"],
            record["employee"],
            record["date"],
            record["category"],
            record["amount"],
            record["doc"],
            record["auth"],
            STATUS_LABEL[lang][record["status"]],
            reasons,
        )
        for column, value in enumerate(values, start=1):
            cell = put(results, number, column, value)
            if column == 5 and value is not None:
                cell.number_format = "#,##0.00"
    fit_widths(results, (10, 22, 12, 14, 12, 16, 16, 12, 70))
    sheet = book.create_sheet(text["sheet"][1])
    for number, (label, key) in enumerate(text["summary"], start=1):
        put(sheet, number, 1, label).font = Font(bold=True)
        cell = put(sheet, number, 2, summary[key])
        if key == "approved_amount":
            cell.number_format = "#,##0.00"
    fit_widths(sheet, (26, 14))
    log = book.create_sheet(text["sheet"][2])
    bold_header(log, text["log"])
    for number, event in enumerate(events, start=2):
        values = (event["ts"], event["step"], event["record_id"], event["outcome"], event["reason"])
        for column, value in enumerate(values, start=1):
            put(log, number, column, value)
    fit_widths(log, (20, 12, 14, 12, 90))
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def log_csv(events):
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerow(("ts", "step", "record_id", "outcome", "reason"))
    for event in events:
        writer.writerow(
            [safe_text(event[key]) for key in ("ts", "step", "record_id", "outcome", "reason")]
        )
    return ("﻿" + buffer.getvalue()).encode("utf-8")
