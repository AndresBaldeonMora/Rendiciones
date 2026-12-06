import csv
import io
import json

from openpyxl import load_workbook

from rendiciones import config
from rendiciones.samples import sample_csv, sample_rows

from .conftest import csv_bytes, run_to_end


def upload(client, data, name="x.csv"):
    return client.post("/api/runs", files={"file": (name, data, "text/csv")})


def sample(client):
    return client.get("/api/samples").json()


def test_health_and_headers(client):
    response = client.get("/api/health")
    assert response.json() == {"status": "ok", "today": "2026-12-03"}
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"


def test_static_page_served(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Rendiciones" in page.text
    assert "cache-control" not in page.headers


def test_sample_run_contract(client):
    info = sample(client)
    assert info["total"] == 40
    assert [s["id"] for s in info["steps"]] == [
        "read",
        "clean",
        "validate",
        "rules",
        "decide",
        "log",
        "export",
    ]
    assert info["steps"][0]["name"] == "Leer archivo"
    assert len(info["records"]) == 40
    assert info["records"][0]["status"] == "pending"
    en = client.get("/api/samples?lang=en").json()
    assert en["steps"][0]["name"] == "Read file"


def test_full_flow_matches_expected_summary(client):
    run_id = sample(client)["run_id"]
    messages = run_to_end(client, run_id)
    payloads = [json.loads(m) for m in messages]
    assert payloads[-1] == {"done": True}
    events = payloads[:-1]
    assert len(events) == 277
    assert {"step", "record_id", "outcome", "reason", "ts"} <= set(events[0])
    assert [e["step"] for e in events][:40] == ["read"] * 40
    snap = client.get(f"/api/runs/{run_id}").json()
    assert snap["done"] is True
    assert snap["summary"]["total"] == 40
    assert (
        snap["summary"]["approved"],
        snap["summary"]["diverted"],
        snap["summary"]["rejected"],
    ) == (24, 11, 5)
    assert snap["summary"]["approved_amount"] == 2982.0
    by_id = {r["id"]: r for r in snap["records"]}
    assert by_id["R-006"]["status"] == "diverted"
    assert [r["code"] for r in by_id["R-006"]["reasons"]] == ["TOPE", "AUTORIZ"]
    assert by_id["R-008"]["reasons"][0]["code"] == "DUP"
    assert by_id["R-012"]["status"] == "rejected"
    assert by_id["R-018"]["reasons"][0]["code"] == "CAMPOS"


def test_second_stream_after_done_just_says_done(client):
    run_id = sample(client)["run_id"]
    run_to_end(client, run_id)
    again = [json.loads(m) for m in run_to_end(client, run_id)]
    assert again == [{"done": True}]


def test_rejected_records_leave_before_rules_step(client):
    run_id = sample(client)["run_id"]
    events = [json.loads(m) for m in run_to_end(client, run_id)][:-1]
    in_rules = {e["record_id"] for e in events if e["step"] == "rules"}
    assert not {"R-012", "R-018", "R-029"} & in_rules
    assert {"R-008", "R-038"} <= in_rules
    decide = [e for e in events if e["step"] == "decide"]
    assert len(decide) == 40


def test_pause_resume_has_no_gaps_or_duplicates(client):
    run_id = sample(client)["run_id"]
    first = [json.loads(m) for m in run_to_end(client, run_id)]
    assert first[-1] == {"done": True}
    client.post(f"/api/runs/{run_id}/reset")
    got = []
    with client.stream("GET", f"/api/runs/{run_id}/events?step=1") as response:
        got += [json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")]
    assert got[-1] == {"paused": True, "step": "read"}
    assert {e["step"] for e in got[:-1]} == {"read"}
    count = len(got) - 1
    with client.stream("GET", f"/api/runs/{run_id}/events?step=1&start={count}") as response:
        got2 = [json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")]
    assert {e["step"] for e in got2[:-1]} == {"clean"}
    rest = [json.loads(m) for m in run_to_end(client, run_id)]
    assert rest[-1] == {"done": True}
    log = client.get(f"/api/runs/{run_id}/log.csv").content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(log)))
    assert len(rows) == 1 + 277
    assert len({(r[1], r[2]) for r in rows[1:]}) == 277


def test_resume_from_client_count_replays_unseen_events(client):
    run_id = sample(client)["run_id"]
    with client.stream("GET", f"/api/runs/{run_id}/events?step=1") as response:
        list(response.iter_lines())
    with client.stream("GET", f"/api/runs/{run_id}/events?start=10&lang=en") as response:
        payloads = [
            json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")
        ]
    assert payloads[-1] == {"done": True}
    assert len(payloads) - 1 == 277 - 10


def test_restart_with_start_zero_clears_previous_events(client):
    run_id = sample(client)["run_id"]
    run_to_end(client, run_id)
    with client.stream("GET", f"/api/runs/{run_id}/events?start=0&step=1") as response:
        list(response.iter_lines())
    rows = list(
        csv.reader(
            io.StringIO(client.get(f"/api/runs/{run_id}/log.csv").content.decode("utf-8-sig"))
        )
    )
    assert len(rows) == 1 + 40


def test_reset_allows_rerun_with_new_thresholds(client):
    run_id = sample(client)["run_id"]
    run_to_end(client, run_id)
    base = client.get(f"/api/runs/{run_id}").json()["summary"]
    put = client.put(
        "/api/rules/TOPE",
        json={"threshold": {"alimentacion": 120, "transporte": 50, "hospedaje": 350}},
    )
    assert put.status_code == 200
    client.post(f"/api/runs/{run_id}/reset")
    assert client.get(f"/api/runs/{run_id}").json()["summary"]["approved"] == 0
    run_to_end(client, run_id)
    after = client.get(f"/api/runs/{run_id}").json()["summary"]
    assert after["approved"] < base["approved"]
    assert after["rejected"] == base["rejected"]


def test_thresholds_are_per_session(tmp_path):
    from fastapi.testclient import TestClient

    from rendiciones.api import create_app

    app = create_app(tmp_path / "s.db")
    with TestClient(app) as a, TestClient(app) as b:
        a.put("/api/rules/FECHA", json={"threshold": {"dias": 90}})
        assert next(r for r in a.get("/api/rules").json() if r["code"] == "FECHA")["values"] == {
            "dias": 90
        }
        assert next(r for r in b.get("/api/rules").json() if r["code"] == "FECHA")["values"] == {
            "dias": 30
        }
        a.delete("/api/rules")
        assert next(r for r in a.get("/api/rules").json() if r["code"] == "FECHA")["values"] == {
            "dias": 30
        }


def test_rule_validation(client):
    assert client.put("/api/rules/NOPE", json={"threshold": {"a": 1}}).status_code == 404
    assert (
        client.put("/api/rules/CAMPOS", json={"threshold": {"a": 1}}).json()["code"]
        == "not_editable"
    )
    assert (
        client.put("/api/rules/FECHA", json={"threshold": {"x": 1}}).json()["code"]
        == "bad_threshold"
    )
    assert (
        client.put("/api/rules/FECHA", json={"threshold": {"dias": "7"}}).json()["code"]
        == "bad_threshold"
    )
    assert (
        client.put("/api/rules/FECHA", json={"threshold": {"dias": -1}}).json()["code"]
        == "bad_threshold"
    )
    assert (
        client.put("/api/rules/FECHA", json={"threshold": {"dias": True}}).json()["code"]
        == "bad_threshold"
    )
    assert client.put("/api/rules/FECHA", json={"threshold": [1]}).status_code == 422
    rules = client.get("/api/rules?lang=en").json()
    assert rules[0]["name"] == "Required fields"
    assert len(rules) == 7


def test_decisions(client):
    run_id = sample(client)["run_id"]
    url = f"/api/runs/{run_id}/records/R-002/decision"
    assert client.post(url, json={"action": "approve"}).json()["code"] == "not_pending"
    run_to_end(client, run_id)
    assert client.post(url, json={"action": "reject"}).json()["code"] == "note_required"
    assert client.post(url, json={"action": "reject", "note": "   "}).status_code == 422
    assert client.post(url, json={"action": "boom"}).json()["code"] == "bad_action"
    asked = client.post(url, json={"action": "ask", "note": "falta boleta"}).json()
    assert asked == {"id": "R-002", "status": "diverted", "asked": True}
    done = client.post(url, json={"action": "approve", "note": "ok"}).json()
    assert done["status"] == "approved"
    assert client.post(url, json={"action": "approve"}).json()["code"] == "not_pending"
    assert (
        client.post(
            f"/api/runs/{run_id}/records/R-008/decision", json={"action": "approve"}
        ).json()["code"]
        == "not_pending"
    )
    assert (
        client.post(
            f"/api/runs/{run_id}/records/ZZZ/decision", json={"action": "approve"}
        ).status_code
        == 404
    )
    snap = client.get(f"/api/runs/{run_id}").json()
    assert snap["summary"]["approved"] == 25
    assert next(r for r in snap["records"] if r["id"] == "R-002")["asked"] is True
    log = list(
        csv.reader(
            io.StringIO(client.get(f"/api/runs/{run_id}/log.csv").content.decode("utf-8-sig"))
        )
    )
    human = [r for r in log if "decisión humana" in r[4]]
    assert [r[3] for r in human] == ["ask", "approve"]
    assert "falta boleta" in human[0][4]
    assert "revisor.demo" in human[0][4]


def test_long_note_is_truncated(client):
    run_id = sample(client)["run_id"]
    run_to_end(client, run_id)
    client.post(
        f"/api/runs/{run_id}/records/R-002/decision", json={"action": "reject", "note": "x" * 900}
    )
    log = list(
        csv.reader(
            io.StringIO(client.get(f"/api/runs/{run_id}/log.csv").content.decode("utf-8-sig"))
        )
    )
    assert len(log[-1][4]) < 600


def test_upload_errors(client):
    r = upload(client, b"id,empleado\nR1,Ana\n")
    assert r.status_code == 422
    assert r.json()["code"] == "missing_columns"
    assert "monto" in r.json()["missing"]
    assert upload(client, b"x", "a.txt").json()["code"] == "bad_type"
    assert upload(client, b"", "a.csv").json()["code"] == "empty_file"
    big = csv_bytes([f"R{i},Ana,2026-11-05,transporte,10,F001-{i}," for i in range(2001)])
    r = upload(client, big)
    assert r.status_code == 413
    assert r.json()["rows"] == 2001


def test_upload_too_large_body(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 100)
    r = upload(client, b"a" * 500)
    assert r.status_code == 413
    assert r.json()["code"] == "too_large"


def test_upload_and_unknown_run(client):
    r = upload(client, csv_bytes(["R1,Ana,2026-11-25,transporte,10,F001-1,"]))
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert client.get("/api/runs/nope").status_code == 404
    assert client.get("/api/runs/nope/events").status_code == 404
    assert client.post("/api/runs/nope/reset").status_code == 404
    assert client.get("/api/runs/nope/export.xlsx").status_code == 404
    assert client.get("/api/runs/nope/log.csv").json()["code"] == "run_not_found"


def test_session_cookie_is_http_only(client):
    response = client.get("/api/rules")
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()


def test_export_xlsx_and_formula_safety(client):
    data = csv_bytes(
        ["R1,=1+1,2026-11-25,transporte,10,F001-1,", "R2,Luis,2026-11-25,transporte,10,F001-2,"]
    )
    run_id = upload(client, data).json()["run_id"]
    run_to_end(client, run_id)
    response = client.get(f"/api/runs/{run_id}/export.xlsx?lang=en")
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats")
    book = load_workbook(io.BytesIO(response.content))
    assert book.sheetnames == ["Results", "Summary", "Log"]
    cell = book["Results"]["B2"]
    assert cell.data_type == "s"
    assert cell.value == "=1+1"
    assert book["Results"]["H2"].value == "Approved"
    assert book["Summary"]["B1"].value == 2


def test_log_csv_neutralises_formulas():
    from rendiciones.exports import log_csv, safe_text

    assert safe_text("=1+1") == "'=1+1"
    assert safe_text("@x") == "'@x"
    assert safe_text("-5") == "'-5"
    assert safe_text("normal") == "normal"
    assert safe_text(None) == ""
    out = log_csv([{"ts": "t", "step": "s", "record_id": "r", "outcome": "o", "reason": "=2+2"}])
    assert "'=2+2" in out.decode("utf-8-sig")


def test_sample_csv_download(client):
    response = client.get("/api/samples/rendiciones_ejemplo.csv")
    assert response.status_code == 200
    assert response.content == sample_csv(config.today())
    assert len(response.content.decode().splitlines()) == 41


def test_sample_dates_are_relative_to_today():
    rows = sample_rows(config.today())
    assert rows[11]["fecha"] == "2026-10-19"
    assert rows[28]["fecha"] == "2026-12-09"


def test_purge_old_runs(tmp_path, monkeypatch):
    from datetime import timedelta

    from rendiciones.service import Service
    from rendiciones.store import Store

    service = Service(Store(tmp_path / "p.db"))
    old_id, _ = service.sample_run("a")
    real_now = config.now
    monkeypatch.setattr("rendiciones.store.now", lambda: real_now() + timedelta(hours=30))
    new_id, _ = service.sample_run("b")
    assert service.store.get_run(old_id) is None
    assert service.store.get_run(new_id) is not None


def test_cli_run_writes_outputs(tmp_path, capsys):
    from rendiciones.cli import main

    source = tmp_path / "in.csv"
    source.write_bytes(sample_csv(config.today()))
    assert main(["run", str(source), "--out", str(tmp_path / "out")]) == 0
    assert "40 rendiciones · 24 aprobadas · 11 derivadas · 5 rechazadas" in capsys.readouterr().out
    assert (tmp_path / "out" / "resultados.xlsx").exists()
    assert (tmp_path / "out" / "log.csv").exists()
    bad = tmp_path / "bad.csv"
    bad.write_bytes(b"id\n1\n")
    assert main(["run", str(bad), "--out", str(tmp_path / "o2")]) == 2
