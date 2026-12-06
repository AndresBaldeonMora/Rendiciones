import asyncio
import json
import secrets

from . import config
from .engine import build_plan
from .intake import parse_upload
from .rules import BY_CODE, RULES, default_thresholds, merge_thresholds, render_reasons
from .samples import sample_csv
from .store import Store

ACTIONS = ("approve", "reject", "ask")
HUMAN = {"es": "decisión humana", "en": "human decision"}
STATUS_LABEL = {
    "es": {
        "approved": "Aprobada",
        "diverted": "Derivada",
        "rejected": "Rechazada",
        "pending": "Pendiente",
    },
    "en": {
        "approved": "Approved",
        "diverted": "Diverted",
        "rejected": "Rejected",
        "pending": "Pending",
    },
}


class ServiceError(Exception):
    def __init__(self, status, code, message, **extra):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra


class Plan:
    def __init__(self, events, evaluations, statuses, index):
        self.events = events
        self.evaluations = evaluations
        self.statuses = statuses
        self.index = index


class Service:
    def __init__(self, store: Store, pace=None):
        self.store = store
        self.pace = pace
        self.plans = {}
        self.cursors = {}
        self.live = {}
        self.epochs = {}

    def forget(self, run_id):
        self.live.pop(run_id, None)
        self.cursors.pop(run_id, None)
        self.plans.pop(run_id, None)
        self.epochs[run_id] = self.epochs.get(run_id, 0) + 1

    def new_run(self, session, filename, data):
        records, changed = parse_upload(data, filename)
        for gone in self.store.purge():
            self.forget(gone)
            self.epochs.pop(gone, None)
        run_id = "r-" + secrets.token_urlsafe(8)
        thresholds = merge_thresholds(self.store.get_thresholds(session))
        self.store.create_run(run_id, session, filename, records, changed, thresholds)
        return run_id, records

    def sample_run(self, session):
        data = sample_csv(config.today())
        return self.new_run(session, "rendiciones_ejemplo.csv", data)

    def require_run(self, run_id):
        run = self.store.get_run(run_id)
        if run is None:
            raise ServiceError(404, "run_not_found", "No existe esa ejecución.")
        return run

    def start_info(self, run_id, lang):
        run = self.require_run(run_id)
        return {
            "run_id": run_id,
            "file": run["filename"],
            "total": run["total"],
            "steps": [
                {"id": step, "name": name}
                for step, name in zip(config.STEP_IDS, config.STEP_NAMES[lang], strict=True)
            ],
            "records": [self.public_record(r, lang) for r in self.store.get_records(run_id)],
        }

    def rows_to_records(self, rows):
        return [
            {
                "id": r["id"],
                "employee": r["employee"],
                "date": r["date"],
                "category": r["category"],
                "amount": r["amount"],
                "doc": r["doc"],
                "auth": r["auth"],
            }
            for r in rows
        ]

    def plan_for(self, run, fresh):
        run_id = run["id"]
        rows = self.store.get_records(run_id)
        if fresh:
            thresholds = merge_thresholds(self.store.get_thresholds(run["session"]))
            self.store.snapshot_thresholds(run_id, thresholds)
        else:
            thresholds = merge_thresholds(json.loads(run["thresholds"]))
        changed = [json.loads(r["changed"]) for r in rows]
        events, evaluations, statuses = build_plan(
            self.rows_to_records(rows), changed, thresholds, config.today()
        )
        index = {row["id"]: i for i, row in enumerate(rows)}
        plan = Plan(events, evaluations, statuses, index)
        self.plans[run_id] = plan
        return plan

    def delay_for(self, size):
        fixed = self.pace if self.pace is not None else config.pace()
        if fixed is not None:
            return fixed
        return max(0.002, min(0.045, 14.0 / max(size, 1)))

    async def stream(self, run_id, lang, single_step=False, start=None):
        run = self.require_run(run_id)
        cursor = self.cursors.get(run_id, run["cursor"])
        if start is not None and start < cursor:
            if start == 0:
                self.reset(run_id)
                run = self.require_run(run_id)
                cursor = 0
            else:
                cursor = start
                self.cursors[run_id] = start
        plan = self.plans.get(run_id)
        if cursor == 0 or plan is None:
            plan = self.plan_for(run, fresh=cursor == 0)
        total = len(plan.events)
        delay = self.delay_for(total)
        token = object()
        epoch = self.epochs.get(run_id, 0)
        self.live[run_id] = token
        batch, decided = [], []
        first_step = plan.events[cursor]["step"] if cursor < total else None
        index = cursor

        def flush(done):
            if batch or decided or done:
                self.store.save_progress(
                    run_id, self.cursors.get(run_id, index), done, batch, decided
                )
                batch.clear()
                decided.clear()

        try:
            while index < total:
                if self.live.get(run_id) is not token:
                    return
                event = plan.events[index]
                if single_step and event["step"] != first_step:
                    break
                stamp = config.stamp()
                text = render_reasons(event["reasons"], lang)
                batch.append(
                    (index, stamp, event["step"], event["record_id"], event["outcome"], text)
                )
                if event["step"] == "decide":
                    position = plan.index[event["record_id"]]
                    decided.append(
                        (
                            event["record_id"],
                            plan.statuses[position],
                            plan.evaluations[position],
                        )
                    )
                index += 1
                self.cursors[run_id] = index
                if len(batch) >= 50:
                    flush(False)
                yield sse(
                    {
                        "step": event["step"],
                        "record_id": event["record_id"],
                        "outcome": event["outcome"],
                        "reason": text,
                        "ts": stamp,
                    }
                )
                if delay:
                    await asyncio.sleep(delay)
            finished = index >= total
            flush(finished)
            if finished:
                yield sse({"done": True})
            else:
                yield sse({"paused": True, "step": first_step})
        finally:
            if self.epochs.get(run_id, 0) == epoch:
                flush(index >= total)
            if self.live.get(run_id) is token:
                del self.live[run_id]

    def reset(self, run_id):
        self.require_run(run_id)
        self.forget(run_id)
        self.store.reset_run(run_id)

    def public_reasons(self, raw, lang):
        reasons = json.loads(raw) if isinstance(raw, str) else raw
        return [
            {"code": r["code"], "effect": r["effect"], "message": render_reasons([r], lang)}
            for r in reasons
        ]

    def public_record(self, row, lang):
        return {
            "id": row["id"],
            "employee": row["employee"],
            "date": row["date"],
            "category": row["category"],
            "amount": row["amount"],
            "doc": row["doc"],
            "auth": row["auth"],
            "status": row["status"],
            "asked": bool(row["asked"]),
            "reasons": self.public_reasons(row["reasons"], lang),
        }

    def summary(self, rows):
        approved = [r for r in rows if r["status"] == "approved"]
        return {
            "total": len(rows),
            "approved": len(approved),
            "diverted": sum(1 for r in rows if r["status"] == "diverted"),
            "rejected": sum(1 for r in rows if r["status"] == "rejected"),
            "approved_amount": round(sum(r["amount"] or 0 for r in approved), 2),
        }

    def snapshot(self, run_id, lang):
        run = self.require_run(run_id)
        rows = self.store.get_records(run_id)
        return {
            "run_id": run_id,
            "file": run["filename"],
            "done": bool(run["done"]),
            "summary": self.summary(rows),
            "records": [self.public_record(r, lang) for r in rows],
        }

    def decide(self, run_id, record_id, action, note, lang):
        self.require_run(run_id)
        if action not in ACTIONS:
            raise ServiceError(422, "bad_action", "Acción no válida.")
        note = " ".join((note or "").split())[: config.MAX_NOTE]
        if action == "reject" and not note:
            raise ServiceError(422, "note_required", "Rechazar exige una nota.")
        row = self.store.get_record(run_id, record_id)
        if row is None:
            raise ServiceError(404, "record_not_found", "No existe ese registro.")
        if row["status"] != "diverted":
            raise ServiceError(409, "not_pending", "El registro no espera una decisión.")
        status = {"approve": "approved", "reject": "rejected", "ask": "diverted"}[action]
        detail = f"{HUMAN[lang]} · {config.WHO}" + (f" · {note}" if note else "")
        self.store.add_decision(
            run_id,
            record_id,
            status,
            action == "ask" or bool(row["asked"]),
            (config.stamp(), "decide", record_id, action, detail),
        )
        return {"id": record_id, "status": status, "asked": action == "ask" or bool(row["asked"])}

    def rules_view(self, session, lang):
        values = merge_thresholds(self.store.get_thresholds(session))
        return [
            {
                "code": rule.code,
                "step": rule.step,
                "effect": rule.effect,
                "name": rule.name[lang],
                "check": rule.check[lang],
                "values": values.get(rule.code, {}),
                "defaults": rule.defaults,
            }
            for rule in RULES
        ]

    def set_rule(self, session, code, threshold):
        rule = BY_CODE.get(code)
        if rule is None:
            raise ServiceError(404, "rule_not_found", "No existe esa regla.")
        if not rule.defaults:
            raise ServiceError(422, "not_editable", "Esa regla no tiene umbral editable.")
        if not isinstance(threshold, dict) or set(threshold) != set(rule.defaults):
            raise ServiceError(422, "bad_threshold", "El umbral no tiene los campos esperados.")
        clean = {}
        for key, value in threshold.items():
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise ServiceError(422, "bad_threshold", f"Valor no numérico en {key}.")
            if not 0 <= value <= 1_000_000:
                raise ServiceError(422, "bad_threshold", f"Valor fuera de rango en {key}.")
            clean[key] = value
        self.store.set_threshold(session, code, clean)
        return {"code": code, "values": clean}

    def reset_rules(self, session):
        for code, values in default_thresholds().items():
            self.store.set_threshold(session, code, values)

    def log_rows(self, run_id):
        self.require_run(run_id)
        return self.store.get_events(run_id)

    def result_rows(self, run_id, lang):
        self.require_run(run_id)
        rows = self.store.get_records(run_id)
        return rows, [self.public_record(r, lang) for r in rows]


def sse(payload):
    return "data: " + json.dumps(payload, ensure_ascii=False) + "\n\n"
