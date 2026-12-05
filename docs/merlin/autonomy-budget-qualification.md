# Autonomy budget qualification ledger

Status: standalone qualification candidate, not deployed or wired to a provider.

This candidate adds a shared SQLite reservation ledger and synthetic tests. Its
research target is a 2% rolling-24-hour share of a precisely identified Codex
allowance, alongside a separate 100-runner-minute ceiling per America/Phoenix day
for Avrea. The two units are never converted into each other.

The current authorization permits minimal monitored Codex automation with a 2%
target. That target is **not a guaranteed hard cap**. This candidate is not a
precondition for that separately authorized monitored workflow, does not change
its scheduling, and must not be represented as enforcing its allowance.

## Scope and interfaces

`Scope` fixes the family, Codex account, Codex allowance identity, and Avrea
account for the database. `Job` binds an idempotency key to an operation digest,
lane, conservative bound, maximum wall time, and runner count. A retry requires
its own job identity and reservation.

The trusted controller owns the database and injects an `Authority` implementation:

- `opening` verifies prior usage and outstanding work before initializing a lane.
- `permit` verifies current reconciliation, an actual cost upper bound, and a
  backend enforcement mechanism for the exact scope and job.
- `confirm` revalidates the original permit immediately before the controller
  consumes its single dispatch opportunity, without extending its deadline.
- `final_charge` verifies both remote termination and final accounting before
  releasing a reservation.

**No production Authority implementation is supplied.** With none, ledger
admission is denied. A configured adapter object, a reference string, or passing
synthetic tests does not establish trustworthy provider evidence.

The ledger never dispatches or stops a job. A future integration must install
and verify backend cost limits, independent hard timeouts, cancellation, identity
binding, authenticated receipts, storage protection, and accounting reconciliation.
Rounded account usage percentages, raw token counts, model estimates, or delayed
snapshots cannot by themselves supply a guaranteed subscription cost bound.

## Tested behavior

Codex qualification units are conservative integer basis points of one pinned
allowance: 200 basis points represent 2%. Pending reservations never expire.
Completed charges remain counted for 24 hours after final accounting, which is
conservative and may underuse the allowance. Denominator changes are rejected.

Avrea qualification units are summed runner-seconds. The ceiling is 6000 seconds
per Phoenix day, subject to a reconciled opening allowance. Parallel runners,
startup, execution, and teardown must fit the reservation. Work must stop before
midnight; unresolved previous-day work blocks admission. No absence of records
is treated as proof of zero prior usage.

Atomic reservations reject concurrent oversubscription. Duplicate reservations
do not grant another dispatch opportunity. Missing or stale evidence, clock
rollback, uncertain termination, and unknown final accounting preserve the hold.
Recorded overruns or contradictory settlement receipts freeze new admissions.
A recorded overrun means the bound was exceeded; the ledger does not retroactively
prevent or erase the charge.

## Verification

The exact source and test strings were executed in memory with Python 3.12,
`sqlite3.connect(":memory:", check_same_thread=False)`, and the standard unittest
runner. All **25 synthetic tests passed**, including concurrent admission,
duplicate dispatch, stale/missing evidence, rolling-window and Phoenix-midnight
boundaries, unresolved cancellation, final-accounting delays, identity changes,
invalid numeric inputs, deadline violations, and overruns.

Source SHA-256:
`22138ce93f8700172564aa25904454d8497d3042a0d7d4015a5d3df86fed38cd`

Test SHA-256:
`ba289e7364f6965ac0d75413a5525d2197592c9c1d50a95a3d2e98b5f136ff61`

From a repository checkout, the same focused suite can be run with:

```sh
PYTHONPATH=python python3 -B -m unittest discover -s tests -p test_autonomy_budget.py -v
```

No provider calls, Avrea jobs, OCI changes, or paid runtime were used for these
tests. GitHub CI is intentionally not requested by this publication.

## Limits and next acceptance test

Testing covered multiple threads sharing one SQLite connection, not separate
hosts, processes, real database crash recovery, or provider accounting/cancellation.
All participating agents must route through one protected controller domain.
A second database, stale database restore, caller bypass, or agent write access
can invalidate the accounting guarantee.

The next consequential test is an independently reviewed, authenticated provider
adapter with a demonstrable conservative cost bound and enforced stop behavior.
Then test durable storage/recovery and the actual dispatch boundary. Until that
evidence exists, this is qualification code only, not a live ChatGPT/Codex hard cap,
a Titan qualification, or approval to deploy.

## License

Only the new files named in `LICENSE.autonomy-budget-qualification` use 0BSD.
Existing repository files retain their existing licensing status and terms.
