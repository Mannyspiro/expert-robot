# SPDX-License-Identifier: 0BSD
"""Synthetic qualification checks. FakeAuthority is NOT a production adapter."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
import sqlite3
import unittest
from zoneinfo import ZoneInfo

from merlin.autonomy_budget import (
    CAP, DAY, Denied, FinalCharge, Job, Ledger, Opening, Permit, Scope,
)

BASE = int(datetime(2026, 12, 5, 12, tzinfo=ZoneInfo("America/Phoenix")).timestamp())
SCOPE = Scope("synthetic-family", "synthetic-codex-account",
              "synthetic-fixed-allowance-v1", "synthetic-avrea-account")


class FakeAuthority:
    """Controlled test oracle with no provider, credentials, or runtime access."""
    spent = 0
    outstanding = 0
    missing_opening = False
    missing_permit = False
    age = 0
    enforcement_reference = "synthetic-hard-bound"

    def opening(self, scope, lane, period, now):
        if self.missing_opening:
            return None
        return Opening(self.spent, CAP[lane], now, self.outstanding, "synthetic-opening")

    def permit(self, scope, job, now):
        if self.missing_permit:
            return None
        return Permit(now - self.age, now + min(20, job.wall_seconds),
                      now + job.wall_seconds, "synthetic-permit", self.enforcement_reference)

    def confirm(self, scope, job, permit, now):
        return None if self.missing_permit else permit

    def final_charge(self, scope, job, receipt, now):
        return receipt


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.now = BASE
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.authority = FakeAuthority()
        self.ledger = Ledger(self.db, SCOPE, self.authority, clock=lambda: self.now)

    def tearDown(self):
        self.db.close()

    def job(self, name="job", bound=100, lane="codex", **kw):
        return Job(name, "a" * 64, lane, bound, **kw)

    def final(self, actual, ref="terminal", stopped=None):
        return FinalCharge(actual, ref, "synthetic-final-billing",
                           self.now if stopped is None else stopped)

    def test_default_denies_and_empty_database_is_not_free_usage(self):
        missing = Ledger(self.db, SCOPE, clock=lambda: self.now)
        with self.assertRaises(Denied):
            missing.reserve(self.job())
        self.authority.missing_opening = True
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job())
        self.assertEqual(self.ledger.status()["held"], 0)

    def test_opening_reconciles_prior_usage_and_outstanding_jobs(self):
        self.authority.spent = 150
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job(bound=51))
        self.assertTrue(self.ledger.reserve(self.job(bound=50)))
        other = sqlite3.connect(":memory:")
        try:
            a = FakeAuthority()
            a.outstanding = 1
            ledger = Ledger(other, SCOPE, a, clock=lambda: self.now)
            with self.assertRaises(Denied):
                ledger.reserve(self.job())
        finally:
            other.close()

    def test_exact_cap_and_one_over(self):
        self.assertTrue(self.ledger.reserve(self.job(bound=200)))
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("over", 1))

    def test_duplicate_does_not_authorize_duplicate_dispatch(self):
        job = self.job()
        self.assertTrue(self.ledger.reserve(job))
        self.assertFalse(self.ledger.reserve(job))
        self.assertEqual(self.ledger.claim(job.id), job)
        with self.assertRaises(Denied):
            self.ledger.claim(job.id)
        with self.assertRaises(Denied):
            self.ledger.reserve(replace(job, operation_digest="b" * 64))

    def test_retries_get_separate_charges(self):
        self.ledger.reserve(self.job("attempt-1", 150))
        self.ledger.claim("attempt-1")
        self.assertTrue(self.ledger.settle("attempt-1", self.final(150)))
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("attempt-2", 51))

    def test_concurrent_reservations_are_atomic(self):
        def reserve(n):
            try:
                return self.ledger.reserve(self.job(str(n), 101))
            except Denied:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(reserve, range(8)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(self.ledger.status()["held"], 1)

    def test_pending_reservations_never_age_out(self):
        self.ledger.reserve(self.job("pending", 200))
        self.now += DAY + 1
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("next", 1))

    def test_completed_charge_expires_only_after_full_24_hours(self):
        self.ledger.reserve(self.job("one", 200))
        self.ledger.claim("one")
        self.ledger.settle("one", self.final(200))
        self.now += DAY - 1
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("too-early", 1))
        self.now += 1
        self.assertTrue(self.ledger.reserve(self.job("at-boundary", 200)))

    def test_stale_missing_and_future_meter_evidence(self):
        for age in (31, -1):
            self.authority.age = age
            with self.assertRaises(Denied):
                self.ledger.reserve(self.job())
        self.authority.age = 0
        self.authority.missing_permit = True
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job())

    def test_enforcement_reference_required_and_claim_rechecks_freshness(self):
        self.authority.enforcement_reference = ""
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job())
        self.authority.enforcement_reference = "synthetic-hard-bound"
        self.ledger.reserve(self.job())
        self.now += 21
        with self.assertRaises(Denied):
            self.ledger.claim("job")
        self.assertEqual(self.ledger.status()["held"], 1)

    def test_unknown_termination_or_final_cost_holds_reservation(self):
        self.ledger.reserve(self.job(bound=200))
        self.ledger.claim("job")
        with self.assertRaises(Denied):
            self.ledger.settle("job", None)
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("next", 1))
        self.assertEqual(self.ledger.status()["held"], 1)

    def test_overrun_is_preserved_and_freezes_ledger(self):
        self.ledger.reserve(self.job(bound=100))
        self.ledger.claim("job")
        self.assertFalse(self.ledger.settle("job", self.final(201)))
        actual = self.db.execute("SELECT actual FROM budget_job WHERE id='job'").fetchone()[0]
        self.assertEqual(actual, 201)
        self.now += DAY * 2
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("next", 1))
        self.assertTrue(self.ledger.status()["breach"])

    def test_terminal_cost_can_be_zero_but_conflicting_receipts_freeze(self):
        self.ledger.reserve(self.job())
        result = self.final(0)
        self.assertTrue(self.ledger.settle("job", result))
        self.assertTrue(self.ledger.settle("job", result))
        self.assertFalse(self.ledger.settle("job", self.final(1, "different")))
        self.assertTrue(self.ledger.status()["breach"])

    def test_clock_rollback(self):
        self.ledger.reserve(self.job())
        self.now -= 1
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("next"))

    def test_identity_and_denominator_cannot_be_changed_on_reopen(self):
        same = Ledger(self.db, SCOPE, self.authority, clock=lambda: self.now)
        same.reserve(self.job(bound=200))
        for field in ("family", "codex_account", "codex_allowance", "avrea_account"):
            with self.assertRaises(Denied):
                Ledger(self.db, replace(SCOPE, **{field: "other"}),
                       self.authority, clock=lambda: self.now)
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("next", 1))

    def test_non_integer_negative_nan_bool_costs(self):
        for value in (-1, 0, True, float("nan"), float("inf"), 1.0):
            with self.assertRaises(Denied):
                self.job(bound=value)
        self.ledger.reserve(self.job())
        for value in (-1, True, float("nan"), float("inf")):
            with self.assertRaises(Denied):
                self.ledger.settle("job", self.final(value))
        self.assertEqual(self.ledger.status()["held"], 1)

    def test_avrea_sums_runners_and_uses_distinct_daily_ceiling(self):
        with self.assertRaises(Denied):
            self.job("bad", 100, "avrea", wall_seconds=60, runners=2)
        self.assertTrue(self.ledger.reserve(self.job("runner", 6000, "avrea",
                                                    wall_seconds=3000, runners=2)))
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("other", 60, "avrea"))
        self.assertTrue(self.ledger.reserve(self.job("codex", 200)))

    def test_avrea_rejects_cross_midnight_reservation(self):
        self.now = int(datetime(2026, 12, 5, 23, 59, 30,
                               tzinfo=ZoneInfo("America/Phoenix")).timestamp())
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("runner", 60, "avrea"))

    def test_unresolved_avrea_job_blocks_next_day_even_with_new_opening(self):
        self.ledger.reserve(self.job("runner", 60, "avrea"))
        self.now += DAY
        with self.assertRaises(Denied):
            self.ledger.reserve(self.job("next", 60, "avrea"))

    def test_late_accounting_for_stopped_job_allows_reconciled_new_day(self):
        self.ledger.reserve(self.job("runner", 60, "avrea"))
        self.ledger.claim("runner")
        stopped = self.now
        self.now += DAY
        self.assertTrue(self.ledger.settle("runner", self.final(60, stopped=stopped)))
        self.assertTrue(self.ledger.reserve(self.job("next", 60, "avrea")))

    def test_missed_hard_deadline_freezes_even_if_charge_is_small(self):
        self.ledger.reserve(self.job("runner", 60, "avrea"))
        self.ledger.claim("runner")
        self.now += 61
        self.assertFalse(self.ledger.settle("runner", self.final(1)))
        self.assertTrue(self.ledger.status()["breach"])

    def test_future_or_pre_authorization_terminal_time_rejected(self):
        self.ledger.reserve(self.job())
        for stopped in (self.now + 1, self.now - 1):
            with self.assertRaises(Denied):
                self.ledger.settle("job", self.final(1, stopped=stopped))
        self.assertEqual(self.ledger.status()["held"], 1)


    def test_revoked_claim_eligibility_holds_reservation(self):
        self.ledger.reserve(self.job())
        self.authority.missing_permit = True
        with self.assertRaises(Denied):
            self.ledger.claim("job")
        self.assertEqual(self.ledger.status()["held"], 1)

    def test_changed_claim_permit_cannot_extend_deadline(self):
        self.ledger.reserve(self.job())
        self.authority.confirm = lambda scope, job, permit, now: replace(
            permit, stop_at=permit.stop_at + 1)
        with self.assertRaises(Denied):
            self.ledger.claim("job")

    def test_conflicting_terminal_time_is_not_idempotent(self):
        self.ledger.reserve(self.job())
        self.ledger.claim("job")
        first = self.final(10)
        self.ledger.settle("job", first)
        self.now += 1
        self.assertFalse(self.ledger.settle("job", replace(first, stopped_at=self.now)))
        self.assertTrue(self.ledger.status()["breach"])


if __name__ == "__main__":
    unittest.main()
