import io
from datetime import date, datetime

import pytest
from openpyxl import Workbook

from rendiciones.intake import (
    IntakeError,
    fold,
    parse_amount,
    parse_date,
    parse_upload,
)

HEADER = "id,empleado,fecha,categoria,monto,comprobante,autorizacion"


def test_amount_formats():
    assert parse_amount(96) == 96.0
    assert parse_amount("96,50") == 96.5
    assert parse_amount("S/ 1 850,00") == 1850.0
    assert parse_amount("1,850.25") == 1850.25
    assert parse_amount("1.850,25") == 1850.25
    assert parse_amount("") is None
    assert parse_amount("abc") is None
    assert parse_amount(None) is None
    assert parse_amount(True) is None
    assert parse_amount(float("inf")) is None
    assert parse_amount("nan") is None


def test_date_formats():
    assert parse_date("2026-11-05") == "2026-11-05"
    assert parse_date("5/11/2026") == "2026-11-05"
    assert parse_date("05-11-2026") == "2026-11-05"
    assert parse_date(date(2026, 11, 5)) == "2026-11-05"
    assert parse_date(datetime(2026, 11, 5, 8, 0)) == "2026-11-05"
    assert parse_date("31/02/2026") == "31/02/2026"
    assert parse_date("ayer") == "ayer"
    assert parse_date(None) == ""


def test_fold():
    assert fold("  Alimentación ") == "alimentacion"


def test_csv_cleaning_reports_changes():
    data = (HEADER + '\nR1, Ana  Paz ,05/11/2026,Alimentación,"95,5",f001-12,\n').encode()
    records, changed = parse_upload(data, "x.csv")
    assert records[0]["employee"] == "Ana Paz"
    assert records[0]["category"] == "alimentacion"
    assert records[0]["doc"] == "F001-12"
    assert records[0]["amount"] == 95.5
    assert records[0]["date"] == "2026-11-05"
    assert set(changed[0]) == {"fecha", "categoria", "comprobante", "empleado", "monto"}


def test_semicolon_and_cp1252():
    data = (
        "id;empleado;fecha;categoria;monto;comprobante\nR1;José;2026-11-05;transporte;10;F001-1\n"
    )
    records, _ = parse_upload(data.encode("cp1252"), "x.csv")
    assert records[0]["employee"] == "José"


def test_header_with_accents_and_case():
    data = (
        b"ID,Empleado,Fecha,Categor\xc3\xada,Monto,Comprobante\n"
        b"R1,Ana,2026-11-05,transporte,10,F001-1\n"
    )
    records, _ = parse_upload(data, "x.csv")
    assert records[0]["category"] == "transporte"


def test_missing_columns_named():
    with pytest.raises(IntakeError) as caught:
        parse_upload(b"id,empleado\nR1,Ana\n", "x.csv")
    assert caught.value.code == "missing_columns"
    assert caught.value.extra["missing"] == ["fecha", "categoria", "monto", "comprobante"]


def test_too_many_rows():
    body = "\n".join(f"R{i},Ana,2026-11-05,transporte,10,F001-{i}" for i in range(2001))
    with pytest.raises(IntakeError) as caught:
        parse_upload((HEADER + "\n" + body).encode(), "x.csv")
    assert caught.value.code == "too_many_rows"
    assert caught.value.extra["rows"] == 2001


def test_exactly_limit_is_accepted():
    body = "\n".join(f"R{i},Ana,2026-11-05,transporte,10,F001-{i}" for i in range(2000))
    records, _ = parse_upload((HEADER + "\n" + body).encode(), "x.csv")
    assert len(records) == 2000


@pytest.mark.parametrize(
    ("data", "name", "code"),
    [
        (b"", "x.csv", "empty_file"),
        (b"\n\n", "x.csv", "empty_file"),
        (HEADER.encode() + b"\n", "x.csv", "empty_file"),
        (b"hola", "x.txt", "bad_type"),
        (b"no es un zip", "x.xlsx", "bad_file"),
    ],
)
def test_bad_inputs(data, name, code):
    with pytest.raises(IntakeError) as caught:
        parse_upload(data, name)
    assert caught.value.code == code


def test_ids_filled_sanitised_and_unique():
    data = (
        HEADER
        + "\n,Ana,2026-11-05,transporte,10,F001-1,\nA/1,Ana,2026-11-05,transporte,10,F001-2,\n"
        "A/1,Ana,2026-11-05,transporte,10,F001-3,\n"
    ).encode()
    records, changed = parse_upload(data, "x.csv")
    assert [r["id"] for r in records] == ["fila-1", "A-1", "A-1-2"]
    assert "id" in changed[2]


def test_xlsx_with_dates_and_numbers():
    book = Workbook()
    sheet = book.active
    sheet.append(["id", "empleado", "fecha", "categoria", "monto", "comprobante", "autorizacion"])
    sheet.append(["R1", "Ana", datetime(2026, 11, 5), "transporte", 12.5, "F001-1", None])
    sheet.append([None, None, None, None, None, None, None])
    sheet.append([2, "Luis", "2026-11-06", "hospedaje", 300, "F001-2", "AUT"])
    buffer = io.BytesIO()
    book.save(buffer)
    records, _ = parse_upload(buffer.getvalue(), "x.xlsx")
    assert len(records) == 2
    assert records[0]["date"] == "2026-11-05"
    assert records[0]["amount"] == 12.5
    assert records[1]["id"] == "2"
    assert records[1]["auth"] == "AUT"
