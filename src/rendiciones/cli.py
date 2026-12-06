import argparse
import asyncio
import sys
import tempfile
from pathlib import Path

from . import exports
from .api import create_app
from .intake import IntakeError
from .service import Service
from .store import Store


def run_file(path, out_dir, lang):
    path = Path(path)
    with tempfile.TemporaryDirectory() as tmp:
        service = Service(Store(Path(tmp) / "run.db"), pace=0)
        run_id, _ = service.new_run("cli", path.name, path.read_bytes())

        async def drain():
            async for _ in service.stream(run_id, lang):
                pass

        asyncio.run(drain())
        snapshot = service.snapshot(run_id, lang)
        _, records = service.result_rows(run_id, lang)
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "resultados.xlsx").write_bytes(
            exports.workbook_bytes(records, snapshot["summary"], service.log_rows(run_id), lang)
        )
        (out / "log.csv").write_bytes(exports.log_csv(service.log_rows(run_id)))
        return snapshot["summary"]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rendiciones")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--db", default=None)
    run = sub.add_parser("run")
    run.add_argument("file")
    run.add_argument("--out", default="salida")
    run.add_argument("--lang", choices=("es", "en"), default="es")
    args = parser.parse_args(argv)
    if args.command == "serve":
        import uvicorn

        db = Path(args.db) if args.db else None
        uvicorn.run(create_app(db), host=args.host, port=args.port)
        return 0
    try:
        summary = run_file(args.file, args.out, args.lang)
    except IntakeError as exc:
        print(exc.message, file=sys.stderr)
        return 2
    print(
        f"{summary['total']} rendiciones · {summary['approved']} aprobadas · "
        f"{summary['diverted']} derivadas · {summary['rejected']} rechazadas"
    )
    return 0
