import pytest
from fastapi.testclient import TestClient

from rendiciones.api import create_app


@pytest.fixture(autouse=True)
def fixed_env(monkeypatch):
    monkeypatch.setenv("RENDICIONES_TODAY", "2026-12-03")
    monkeypatch.setenv("RENDICIONES_PACE", "0")


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "t.db")) as c:
        yield c


def csv_bytes(rows, header="id,empleado,fecha,categoria,monto,comprobante,autorizacion"):
    return (header + "\n" + "\n".join(rows) + "\n").encode("utf-8")


def run_to_end(client, run_id, lang="es"):
    with client.stream("GET", f"/api/runs/{run_id}/events?lang={lang}") as response:
        return [line[6:] for line in response.iter_lines() if line.startswith("data: ")]
