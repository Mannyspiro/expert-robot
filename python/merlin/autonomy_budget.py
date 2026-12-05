# SPDX-License-Identifier: 0BSD
"""Qualification ledger; NOT a provider meter, runtime adapter, or live hard cap.

Only a trusted controller may own this database, construct Scope, inject Authority,
and call claim(). Agents must not receive database write access or authority objects.
All family descendants/retries must route through this one controller domain.
A second database, restored old database, or bypassing caller breaks that guarantee.

Units: Codex basis points of ONE pinned allowance (200 bp = 2%); Avrea summed
runner-seconds per America/Phoenix day (6000 seconds = 100 minutes). The authority
must round costs UP and availability DOWN. Rounded account usage percentages,
raw tokens, self-reported flags, and a model estimate are NOT valid cost bounds.

Authority must independently authenticate opening/usage/final accounting receipts,
prove current reconciliation or exclusive control, and bind an enforceable backend
cost ceiling, cancellation, and hard timeout to each permit. No production Authority
is supplied: without one, admission fails closed. This ledger never starts/stops jobs.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, time as day_time, timedelta
import json
import sqlite3
import threading
import time
from typing import Protocol
from zoneinfo import ZoneInfo

DAY = 86400
FRESH = 30
CAP = {"codex": 200, "avrea": 6000}
PHOENIX = ZoneInfo("America/Phoenix")


class Denied(RuntimeError):
    pass


def integer(value, minimum=0):
    if type(value) is not int or not minimum <= value <= 10**12:
        raise Denied("invalid bounded integer")
    return value


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise Denied("invalid identity/reference")
    return value


@dataclass(frozen=True)
class Scope:
    family: str
    codex_account: str
    codex_allowance: str
    avrea_account: str

    def __post_init__(self):
        for value in asdict(self).values():
            label(value)


@dataclass(frozen=True)
class Job:
    id: str
    operation_digest: str
    lane: str
    bound: int
    wall_seconds: int = 60
    runners: int = 1

    def __post_init__(self):
        label(self.id)
        if (not isinstance(self.operation_digest, str)
                or len(self.operation_digest) != 64
                or any(c not in "0123456789abcdef" for c in self.operation_digest)):
            raise Denied("operation digest must be lowercase SHA-256")
        if self.lane not in CAP:
            raise Denied("unknown resource lane")
        integer(self.bound, 1)
        integer(self.wall_seconds, 1)
        integer(self.runners, 1)
        if self.lane == "avrea" and self.bound < self.wall_seconds * self.runners:
            raise Denied("reserve summed runner time, including startup/teardown")


@dataclass(frozen=True)
class Opening:
    spent: int
    allowance: int
    observed_at: int
    outstanding_jobs: int
    reference: str


@dataclass(frozen=True)
class Permit:
    observed_at: int
    admit_until: int
    stop_at: int
    reference: str
    enforcement_reference: str


@dataclass(frozen=True)
class FinalCharge:
    actual: int
    terminal_reference: str
    accounting_reference: str
    stopped_at: int


class Authority(Protocol):
    """Trusted operator adapter, never implemented by the research model.

    Return None on unknown, stale, rounded, unverifiable or unbounded evidence.
    Bind every result to the exact supplied scope/job/period. opening() must cover
    prior work, including other controllers, and may not infer zero from absence.
    permit() must not dispatch. It attests reconciliation and an enforceable cost
    bound for Job.bound, not merely an available cancellation API.
    confirm() revalidates the exact original permit at dispatch without extending it.
    final_charge() returns only final accounted cost AND verified remote termination.
    """
    def opening(self, scope: Scope, lane: str, period: str, now: int) -> Opening | None: ...
    def permit(self, scope: Scope, job: Job, now: int) -> Permit | None: ...
    def confirm(self, scope: Scope, job: Job, permit: Permit,
                now: int) -> Permit | None: ...
    def final_charge(self, scope: Scope, job: Job, receipt: object,
                     now: int) -> FinalCharge | None: ...


class Ledger:
    """SQLite atomic reservations for an operator-owned shared controller domain.

    Supply a durable protected connection in an eventual integration; tests use
    :memory:. Reopening with another family/account/denominator is rejected.
    Store is never automatically reset, refilled, or cleared after a crash.
    Completed Codex cost is retained for 24h AFTER final accounting (conservative).
    """
    def __init__(self, db: sqlite3.Connection, scope: Scope,
                 authority: Authority | None = None, *, clock=None):
        if not isinstance(db, sqlite3.Connection) or not isinstance(scope, Scope):
            raise Denied("protected database and fixed Scope required")
        self.db, self.scope, self.authority = db, scope, authority
        self.clock = clock or (lambda: int(time.time()))
        self.lock = threading.RLock()
        self.db.execute("PRAGMA busy_timeout=5000")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS budget_meta (
              id INTEGER PRIMARY KEY CHECK(id=1), identity TEXT NOT NULL,
              last_clock INTEGER NOT NULL, breach TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS budget_opening (
              lane TEXT NOT NULL, period TEXT NOT NULL, allowance INTEGER NOT NULL,
              spent INTEGER NOT NULL, observed INTEGER NOT NULL, reference TEXT NOT NULL,
              PRIMARY KEY(lane,period));
            CREATE TABLE IF NOT EXISTS budget_job (
              id TEXT PRIMARY KEY, payload TEXT NOT NULL, lane TEXT NOT NULL,
              period TEXT NOT NULL, reserved INTEGER NOT NULL, permit TEXT NOT NULL,
              state TEXT NOT NULL, reserved_at INTEGER NOT NULL, actual INTEGER, charged_at INTEGER,
              terminal TEXT, accounting TEXT, stopped_at INTEGER);
        """)
        identity = json.dumps(asdict(scope), sort_keys=True)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO budget_meta VALUES(1,?,0,'')", (identity,))
        if self.db.execute("SELECT identity FROM budget_meta").fetchone() != (identity,):
            raise Denied("ledger identity/denominator mismatch")

    @contextmanager
    def transaction(self):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                now = integer(self.clock(), 1)
                last, breach = self.db.execute(
                    "SELECT last_clock,breach FROM budget_meta WHERE id=1").fetchone()
                if now < last:
                    raise Denied("clock rollback")
                self.db.execute("UPDATE budget_meta SET last_clock=? WHERE id=1", (now,))
                yield now, breach
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise

    def _adapter(self):
        if self.authority is None:
            raise Denied("trusted meter/cost-bound/enforcement adapter unavailable")
        return self.authority

    @staticmethod
    def _period(lane, now):
        return "*" if lane == "codex" else datetime.fromtimestamp(now, PHOENIX).date().isoformat()

    @staticmethod
    def _fresh(observed, now):
        integer(observed, 1)
        if not 0 <= now - observed <= FRESH:
            raise Denied("meter evidence stale or future-dated")

    def _opening(self, lane, period, now):
        row = self.db.execute(
            "SELECT allowance,spent,observed FROM budget_opening WHERE lane=? AND period=?",
            (lane, period)).fetchone()
        if row is not None:
            return row
        value = self._adapter().opening(self.scope, lane, period, now)
        if not isinstance(value, Opening):
            raise Denied("reconciled opening evidence unavailable")
        integer(value.spent)
        integer(value.allowance, 1)
        integer(value.outstanding_jobs)
        label(value.reference)
        self._fresh(value.observed_at, now)
        if value.outstanding_jobs or value.allowance > CAP[lane]:
            raise Denied("unreconciled outstanding work or excessive opening allowance")
        if lane == "codex" and value.allowance != CAP[lane]:
            raise Denied("Codex denominator must use the fixed 200-basis-point ceiling")
        self.db.execute("INSERT INTO budget_opening VALUES(?,?,?,?,?,?)",
                        (lane, period, value.allowance, value.spent,
                         value.observed_at, value.reference))
        return value.allowance, value.spent, value.observed_at

    def _permit(self, job, now):
        value = self._adapter().permit(self.scope, job, now)
        if not isinstance(value, Permit):
            raise Denied("trusted cost bound, reconciliation, or stopping proof unavailable")
        self._validate_permit(job, value, now)
        return value

    def _validate_permit(self, job, value, now):
        label(value.reference)
        label(value.enforcement_reference)
        self._fresh(value.observed_at, now)
        integer(value.admit_until, 1)
        integer(value.stop_at, 1)
        if not now < value.admit_until <= value.stop_at <= now + job.wall_seconds:
            raise Denied("invalid admission/hard-stop interval")
        if job.lane == "avrea":
            today = datetime.fromtimestamp(now, PHOENIX).date()
            midnight = int(datetime.combine(today + timedelta(days=1), day_time(), PHOENIX).timestamp())
            if value.stop_at >= midnight:
                raise Denied("Avrea reservation must stop before Phoenix midnight")

    def reserve(self, job: Job) -> bool:
        """True only for a new reservation; False means duplicate, NOT permission."""
        if not isinstance(job, Job):
            raise Denied("validated Job required")
        payload = json.dumps(asdict(job), sort_keys=True)
        with self.transaction() as (now, breach):
            if breach:
                raise Denied("ledger frozen after breach: " + breach)
            self._adapter()
            old = self.db.execute("SELECT payload FROM budget_job WHERE id=?", (job.id,)).fetchone()
            if old:
                if old != (payload,):
                    raise Denied("idempotency key reused for a different operation")
                return False
            period = self._period(job.lane, now)
            if job.lane == "avrea" and self.db.execute(
                    "SELECT 1 FROM budget_job WHERE lane='avrea' AND actual IS NULL AND period<>?",
                    (period,)).fetchone():
                raise Denied("earlier-day Avrea work remains unresolved")
            allowance, spent, observed = self._opening(job.lane, period, now)
            permit = self._permit(job, now)
            if job.lane == "codex":
                if observed <= now - DAY:
                    spent = 0
                rows = self.db.execute(
                    "SELECT reserved,actual,charged_at FROM budget_job WHERE lane='codex'").fetchall()
                used = sum(r if a is None else a if t > now - DAY else 0 for r, a, t in rows)
            else:
                rows = self.db.execute(
                    "SELECT reserved,actual FROM budget_job WHERE lane='avrea' AND period=?",
                    (period,)).fetchall()
                used = sum(r if a is None else a for r, a in rows)
            if spent + used + job.bound > allowance:
                raise Denied("shared resource ceiling exceeded")
            self.db.execute("INSERT INTO budget_job VALUES(?,?,?,?,?,?,'reserved',?,NULL,NULL,NULL,NULL,NULL)",
                            (job.id, payload, job.lane, period, job.bound,
                             json.dumps(asdict(permit), sort_keys=True), now))
            return True

    def claim(self, job_id: str) -> Job:
        """Atomically consume one dispatch opportunity BEFORE the provider call.

        Caller must use the permit's already-installed hard bound. Crash after claim
        leaves the reservation held. Do not automatically retry dispatch after an
        ambiguous network result; reconcile the remote operation first.
        """
        with self.transaction() as (now, breach):
            if breach:
                raise Denied("ledger frozen")
            self._adapter()
            row = self.db.execute(
                "SELECT payload,permit,state FROM budget_job WHERE id=?", (label(job_id),)).fetchone()
            if row is None or row[2] != "reserved":
                raise Denied("missing or already-consumed dispatch opportunity")
            job, permit = Job(**json.loads(row[0])), Permit(**json.loads(row[1]))
            self._validate_permit(job, permit, now)
            confirm = getattr(self._adapter(), "confirm", None)
            if not callable(confirm) or confirm(self.scope, job, permit, now) != permit:
                raise Denied("original bounded permit no longer verified")
            self.db.execute("UPDATE budget_job SET state='claimed' WHERE id=?", (job.id,))
            return job

    def settle(self, job_id: str, receipt: object) -> bool:
        """Return false on recorded overrun/conflict; uncertain evidence holds all."""
        with self.transaction() as (now, _breach):
            row = self.db.execute(
                "SELECT payload,reserved,actual,terminal,accounting,permit,stopped_at,reserved_at FROM budget_job WHERE id=?",
                (label(job_id),)).fetchone()
            if row is None:
                raise Denied("unknown reservation")
            job = Job(**json.loads(row[0]))
            value = self._adapter().final_charge(self.scope, job, receipt, now)
            if not isinstance(value, FinalCharge):
                raise Denied("verified termination AND final accounting required")
            integer(value.actual)
            label(value.terminal_reference)
            label(value.accounting_reference)
            integer(value.stopped_at, 1)
            if value.stopped_at > now:
                raise Denied("termination timestamp is in the future")
            permit = Permit(**json.loads(row[5]))
            if value.stopped_at < row[7]:
                raise Denied("termination precedes authorization")
            if row[2] is not None:
                if (row[2:5] == (value.actual, value.terminal_reference, value.accounting_reference)
                        and row[6] == value.stopped_at):
                    return not bool(_breach)
                self.db.execute("UPDATE budget_meta SET breach='conflicting settlement' WHERE id=1")
                return False
            self.db.execute(
                "UPDATE budget_job SET actual=?,charged_at=?,terminal=?,accounting=?,stopped_at=?,state='settled' WHERE id=?",
                (value.actual, now, value.terminal_reference, value.accounting_reference,
                 value.stopped_at, job.id))
            if value.actual > row[1] or value.stopped_at > permit.stop_at:
                self.db.execute("UPDATE budget_meta SET breach='cost or hard deadline exceeded reserved bound' WHERE id=1")
                return False
            return True

    def status(self):
        """Local ledger evidence only; never provider usage or proof of protection."""
        with self.lock:
            return {
                "scope": asdict(self.scope),
                "breach": self.db.execute("SELECT breach FROM budget_meta WHERE id=1").fetchone()[0],
                "held": self.db.execute("SELECT COUNT(*) FROM budget_job WHERE actual IS NULL").fetchone()[0],
                "adapter_configured": self.authority is not None,
                "live_provider_integration": False,
            }
