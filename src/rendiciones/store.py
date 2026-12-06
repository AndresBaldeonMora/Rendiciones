import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import timedelta

from .config import MAX_RUNS, RUN_TTL_HOURS, now

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
    id TEXT PRIMARY KEY,
    session TEXT NOT NULL,
    created_at TEXT NOT NULL,
    filename TEXT NOT NULL,
    total INTEGER NOT NULL,
    cursor INTEGER NOT NULL DEFAULT 0,
    done INTEGER NOT NULL DEFAULT 0,
    thresholds TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS records(
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    id TEXT NOT NULL,
    employee TEXT NOT NULL,
    date TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL,
    doc TEXT NOT NULL,
    auth TEXT NOT NULL,
    changed TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    reasons TEXT NOT NULL DEFAULT '[]',
    asked INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(run_id, seq)
);
CREATE INDEX IF NOT EXISTS records_by_id ON records(run_id, id);
CREATE TABLE IF NOT EXISTS events(
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    ts TEXT NOT NULL,
    step TEXT NOT NULL,
    record_id TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY(run_id, seq)
);
CREATE TABLE IF NOT EXISTS rules(
    session TEXT NOT NULL,
    code TEXT NOT NULL,
    threshold TEXT NOT NULL,
    PRIMARY KEY(session, code)
);
"""


class Store:
    def __init__(self, path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db

    def purge(self):
        limit = (now() - timedelta(hours=RUN_TTL_HOURS)).replace(tzinfo=None).isoformat()
        with self.connect() as db:
            old = [
                r["id"] for r in db.execute("SELECT id FROM runs WHERE created_at < ?", (limit,))
            ]
            extra = db.execute(
                "SELECT id FROM runs ORDER BY created_at DESC LIMIT -1 OFFSET ?", (MAX_RUNS,)
            ).fetchall()
            doomed = old + [r["id"] for r in extra]
            for run_id in doomed:
                db.execute("DELETE FROM records WHERE run_id = ?", (run_id,))
                db.execute("DELETE FROM events WHERE run_id = ?", (run_id,))
                db.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        return doomed

    def create_run(self, run_id, session, filename, records, changed, thresholds):
        stamp = now().replace(tzinfo=None).isoformat(timespec="seconds")
        with self.connect() as db:
            db.execute(
                "INSERT INTO runs(id, session, created_at, filename, total, thresholds)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (run_id, session, stamp, filename, len(records), json.dumps(thresholds)),
            )
            db.executemany(
                "INSERT INTO records(run_id, seq, id, employee, date, category, amount, doc,"
                " auth, changed) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        run_id,
                        seq,
                        r["id"],
                        r["employee"],
                        r["date"],
                        r["category"],
                        r["amount"],
                        r["doc"],
                        r["auth"],
                        json.dumps(changed[seq]),
                    )
                    for seq, r in enumerate(records)
                ],
            )

    def get_run(self, run_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

    def get_records(self, run_id):
        with self.connect() as db:
            rows = db.execute(
                "SELECT * FROM records WHERE run_id = ? ORDER BY seq", (run_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_record(self, run_id, record_id):
        with self.connect() as db:
            row = db.execute(
                "SELECT * FROM records WHERE run_id = ? AND id = ?", (run_id, record_id)
            ).fetchone()
        return dict(row) if row else None

    def snapshot_thresholds(self, run_id, thresholds):
        with self.connect() as db:
            db.execute(
                "UPDATE runs SET thresholds = ? WHERE id = ?", (json.dumps(thresholds), run_id)
            )

    def save_progress(self, run_id, cursor, done, events, decided):
        with self.connect() as db:
            db.executemany(
                "INSERT OR REPLACE INTO events(run_id, seq, ts, step, record_id, outcome, reason)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(run_id, *event) for event in events],
            )
            db.executemany(
                "UPDATE records SET status = ?, reasons = ? WHERE run_id = ? AND id = ?",
                [(status, json.dumps(reasons), run_id, rid) for rid, status, reasons in decided],
            )
            db.execute(
                "UPDATE runs SET cursor = MAX(cursor, ?), done = MAX(done, ?) WHERE id = ?",
                (cursor, 1 if done else 0, run_id),
            )

    def reset_run(self, run_id):
        with self.connect() as db:
            db.execute("DELETE FROM events WHERE run_id = ?", (run_id,))
            db.execute(
                "UPDATE records SET status = 'pending', reasons = '[]', asked = 0 WHERE run_id = ?",
                (run_id,),
            )
            db.execute("UPDATE runs SET cursor = 0, done = 0 WHERE id = ?", (run_id,))

    def get_events(self, run_id):
        with self.connect() as db:
            rows = db.execute(
                "SELECT ts, step, record_id, outcome, reason FROM events WHERE run_id = ?"
                " ORDER BY seq",
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_decision(self, run_id, record_id, status, asked, event):
        with self.connect() as db:
            db.execute(
                "UPDATE records SET status = ?, asked = ? WHERE run_id = ? AND id = ?",
                (status, 1 if asked else 0, run_id, record_id),
            )
            seq = db.execute(
                "SELECT COALESCE(MAX(seq), -1) + 1 FROM events WHERE run_id = ?", (run_id,)
            ).fetchone()[0]
            db.execute(
                "INSERT INTO events(run_id, seq, ts, step, record_id, outcome, reason)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, seq, *event),
            )

    def get_thresholds(self, session):
        with self.connect() as db:
            rows = db.execute(
                "SELECT code, threshold FROM rules WHERE session = ?", (session,)
            ).fetchall()
        return {row["code"]: json.loads(row["threshold"]) for row in rows}

    def set_threshold(self, session, code, values):
        with self.connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO rules(session, code, threshold) VALUES (?, ?, ?)",
                (session, code, json.dumps(values)),
            )
