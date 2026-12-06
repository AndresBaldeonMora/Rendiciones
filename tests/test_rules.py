from datetime import date

from rendiciones.rules import (
    default_thresholds,
    evaluate,
    merge_thresholds,
    money,
    parse_iso,
    render_reasons,
    status_of,
)

TODAY = date(2026, 12, 3)


def rec(**over):
    base = {
        "id": "R-1",
        "employee": "Ana",
        "date": "2026-11-20",
        "category": "transporte",
        "amount": 50.0,
        "doc": "F001-000001",
        "auth": "",
    }
    base.update(over)
    return base


def codes(record, thresholds=None, others=()):
    records = [*others, record]
    result = evaluate(records, thresholds or default_thresholds(), TODAY)[-1]
    return [r["code"] for r in result]


def test_clean_record_passes():
    assert codes(rec()) == []


def test_missing_fields_reject():
    assert codes(rec(employee="")) == ["CAMPOS"]
    assert codes(rec(amount=None)) == ["CAMPOS"]
    assert codes(rec(amount=0)) == ["CAMPOS"]
    assert codes(rec(date="no-fecha")) == ["CAMPOS"]


def test_date_limits():
    assert codes(rec(date="2026-10-19")) == ["FECHA"]
    assert codes(rec(date="2026-12-09")) == ["FECHA"]
    assert codes(rec(date="2026-11-03")) == []
    assert codes(rec(date="2026-11-02")) == ["FECHA"]


def test_threshold_changes_result():
    thr = merge_thresholds({"FECHA": {"dias": 60}})
    assert codes(rec(date="2026-10-19"), thr) == []


def test_cap_per_category():
    assert codes(rec(category="alimentacion", amount=120)) == []
    assert codes(rec(category="alimentacion", amount=120.5)) == ["TOPE"]
    assert codes(rec(category="hospedaje", amount=351)) == ["TOPE"]
    assert codes(rec(category="transporte", amount=81)) == ["TOPE"]


def test_unknown_category_diverts_without_cap():
    assert codes(rec(category="capacitacion", amount=9000, auth="x")) == ["CATEG"]


def test_receipt_format():
    assert codes(rec(doc="BOLETA 77")) == ["COMPROBANTE"]
    assert codes(rec(doc="F1-22")) == ["COMPROBANTE"]
    assert codes(rec(doc="B002-12345678")) == []
    assert codes(rec(doc="B002-123456789")) == ["COMPROBANTE"]


def test_duplicate_only_flags_later_rows():
    first = rec(id="R-0")
    result = evaluate([first, rec()], default_thresholds(), TODAY)
    assert result[0] == []
    assert [r["code"] for r in result[1]] == ["DUP"]


def test_authorisation():
    assert codes(rec(category="hospedaje", amount=1850)) == ["TOPE", "AUTORIZ"]
    assert codes(rec(category="hospedaje", amount=1850, auth="AUT-1")) == ["TOPE"]
    assert codes(rec(category="hospedaje", amount=1850, auth="no")) == ["TOPE", "AUTORIZ"]
    assert codes(rec(amount=1500, category="otra", auth="")) == ["CATEG"]


def test_status_rules():
    assert status_of([]) == "approved"
    assert status_of([{"effect": "divert"}]) == "diverted"
    assert status_of([{"effect": "divert"}, {"effect": "reject"}]) == "rejected"


def test_messages_in_both_languages():
    reasons = evaluate([rec(category="alimentacion", amount=146.8)], default_thresholds(), TODAY)[0]
    assert render_reasons(reasons, "es") == (
        "Monto de S/ 146,80 supera el tope de alimentacion: S/ 120,00"
    )
    assert "exceeds the alimentacion cap" in render_reasons(reasons, "en")
    old = evaluate([rec(date="2026-10-19")], default_thresholds(), TODAY)[0]
    assert render_reasons(old, "es") == "Fecha de hace 45 días; el plazo es 30"
    fut = evaluate([rec(date="2026-12-09")], default_thresholds(), TODAY)[0]
    assert render_reasons(fut, "en") == "Date is in the future"


def test_money_and_iso():
    assert money(1850) == "S/ 1 850,00"
    assert money(None) == "S/ 0,00"
    assert parse_iso("2026-02-30") is None
    assert parse_iso(None) is None
    assert parse_iso("2026-02-28") == date(2026, 2, 28)


def test_merge_ignores_unknown_keys():
    merged = merge_thresholds({"TOPE": {"transporte": 10, "otra": 1}, "XX": {"a": 1}})
    assert merged["TOPE"]["transporte"] == 10
    assert "otra" not in merged["TOPE"]
    assert "XX" not in merged
