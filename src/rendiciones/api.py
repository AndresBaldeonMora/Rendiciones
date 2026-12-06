import secrets
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config, exports
from .intake import IntakeError
from .samples import sample_csv
from .service import Service, ServiceError
from .store import Store

WEB = Path(__file__).parent / "web"
COOKIE = "rd_session"
CSP = (
    "default-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; frame-ancestors 'none'; base-uri 'none'; "
    "form-action 'self'"
)


class Decision(BaseModel):
    action: str
    note: str = ""


class Threshold(BaseModel):
    threshold: dict


def create_app(db_path=None):
    service = Service(Store(db_path or config.db_path()))
    app = FastAPI(title="Rendiciones", version="0.1.0", docs_url=None, redoc_url=None)
    app.state.service = service

    def session_of(request: Request, response: Response):
        token = request.cookies.get(COOKIE)
        if not token or len(token) > 64:
            token = secrets.token_urlsafe(16)
            response.set_cookie(
                COOKIE, token, httponly=True, samesite="lax", max_age=86400 * 7, secure=False
            )
        return token

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError):
        body = {"code": exc.code, "message": exc.message, **exc.extra}
        return JSONResponse(body, status_code=exc.status)

    @app.exception_handler(IntakeError)
    async def intake_error(request: Request, exc: IntakeError):
        body = {"code": exc.code, "message": exc.message, **exc.extra}
        status = 413 if exc.code == "too_many_rows" else 422
        return JSONResponse(body, status_code=status)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "today": config.today().isoformat()}

    @app.get("/api/samples")
    def samples(request: Request, response: Response, lang: str = "es"):
        run_id, _ = service.sample_run(session_of(request, response))
        return service.start_info(run_id, config.lang_of(lang))

    @app.get("/api/samples/rendiciones_ejemplo.csv")
    def sample_file():
        return Response(
            sample_csv(config.today()),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="rendiciones_ejemplo.csv"'},
        )

    @app.post("/api/runs")
    async def upload(
        request: Request,
        response: Response,
        file: UploadFile = File(...),  # noqa: B008
        lang: str = "es",
    ):
        data = await file.read(config.MAX_UPLOAD_BYTES + 1)
        if len(data) > config.MAX_UPLOAD_BYTES:
            return JSONResponse(
                {"code": "too_large", "message": "El archivo supera los 2 MB."}, status_code=413
            )
        run_id, _ = service.new_run(session_of(request, response), file.filename or "", data)
        return service.start_info(run_id, config.lang_of(lang))

    @app.get("/api/runs/{run_id}/events")
    async def events(
        run_id: str,
        lang: str = "es",
        step: int = Query(0, ge=0, le=1),
        start: int | None = Query(None, ge=0),
    ):
        service.require_run(run_id)
        stream = service.stream(run_id, config.lang_of(lang), single_step=bool(step), start=start)
        return StreamingResponse(
            stream,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/runs/{run_id}")
    def snapshot(run_id: str, lang: str = "es"):
        return service.snapshot(run_id, config.lang_of(lang))

    @app.post("/api/runs/{run_id}/reset")
    def reset(run_id: str):
        service.reset(run_id)
        return {"run_id": run_id, "reset": True}

    @app.post("/api/runs/{run_id}/records/{record_id}/decision")
    def decision(run_id: str, record_id: str, body: Decision, lang: str = "es"):
        return service.decide(run_id, record_id, body.action, body.note, config.lang_of(lang))

    @app.get("/api/runs/{run_id}/log.csv")
    def log_csv(run_id: str):
        data = exports.log_csv(service.log_rows(run_id))
        return Response(
            data,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="log.csv"'},
        )

    @app.get("/api/runs/{run_id}/export.xlsx")
    def export(run_id: str, lang: str = "es"):
        lang = config.lang_of(lang)
        rows, records = service.result_rows(run_id, lang)
        data = exports.workbook_bytes(
            records, service.summary(rows), service.log_rows(run_id), lang
        )
        name = quote("rendiciones_resultados.xlsx")
        return Response(
            data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )

    @app.get("/api/rules")
    def rules(request: Request, response: Response, lang: str = "es"):
        return service.rules_view(session_of(request, response), config.lang_of(lang))

    @app.put("/api/rules/{code}")
    def put_rule(code: str, body: Threshold, request: Request, response: Response):
        return service.set_rule(session_of(request, response), code, body.threshold)

    @app.delete("/api/rules")
    def delete_rules(request: Request, response: Response):
        service.reset_rules(session_of(request, response))
        return {"reset": True}

    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app
