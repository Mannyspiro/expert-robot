# Bounded parameter learning

This original dependency-free experiment uses the unchanged synthetic
`../core/world.mjs`. It tunes three controller thresholds; it does not train an
LLM, rewrite source, control hardware or promote a production policy.

**Objective:** seconds with energy >=20% capacity, toy temperature <=38.4 C and
fatigue <=0.55. These are experiment assumptions, not physical safety limits.
Each scenario also executes the core's survey/build/verify job.

Generation 1 tries four declared threshold choices. Generation 2 tries four
bounded mutations of the best feasible search policy. Both use only three
search scenarios. One winner is then frozen before three distinct held-out
scenarios are run once. No held-out feedback guides search. Acceptance requires
>=5 extra mean ready seconds, no paired readiness decline, no added depleted,
hot or high-fatigue ticks, no slower/missing project, conserved energy and exact
checkpoint replay. Otherwise the **actual accepted parameters revert to the
baseline**. Passing retains an offline candidate only. Six authored scenarios
cannot establish statistical generalization or frontier-model self-improvement.

## Actual result: candidate rejected

The recorded run completed both search generations and all 33 evaluations.
`g1_shade` improved search mean readiness from 488.50 to 494.47 seconds;
all four generation-2 mutations tied that winner. On the three final cases,
the frozen candidate averaged 497.67 seconds versus the baseline's 495.43:
a 2.23-second gain, below the preregistered 5-second requirement.
The accepted parameters therefore reverted to the baseline. Nothing was
promoted to production, and no source was rewritten.

The held-out baseline also exposes a benchmark limitation: 495.43 of 500
possible seconds leaves only 4.57 seconds of headroom, so the 5-second gate
was unreachable on this set even for a perfect controller. The gate was not
weakened after observing the result. Any future experiment needs a new
preregistration with less saturated cases or a feasible effect threshold and
fresh final cases. See `run/results.json`, `VERIFICATION.json` and
`INDEPENDENT_REVIEW.json`. The final world checkpoint is candidate evaluation
evidence, not an accepted production state.

The user-authorized script uses supported `applyManualAction` enums. Core `user`
event labels reflect that adapter; results identify deterministic scripted
decisions, never LLM outputs or interactive human choices.

## Bounds and recovery

33 evaluations x (5,000 main +64 replay ticks) = **167,112 ticks**, below the
180,000 cap. Each main scenario spans 500 simulated seconds. Results, including
transient file replacements, are capped at 5 MB. Source/tests are separate.
Wall/CPU time and process peak RSS are measured; local energy and total monetary
cost remain unknown. No network or paid API is used.

Hash-checked checkpoints pin source, core and plan. Work is reserved durably
before each evaluation. Resume skips completed scenarios; an interrupted one
restarts and its old reservation is never reclaimed, conservatively bounding
unknown crash work. Single writer only: remove a stale lock only after confirming
the crashed process ended. Hashes do not protect against hostile store rewrites.

Every scenario restores a midpoint core checkpoint and compares 64 subsequent
ticks with uninterrupted execution, including controller memory. The first
fixture and last world are retained. Completed checkpoints can regenerate reports
without more ticks. Final world is evidence, not an accepted production state.

```sh
node --test embodied_forge_work/improvement/experiment.test.mjs
node embodied_forge_work/improvement/experiment.mjs embodied_forge_work/improvement/run 1
node embodied_forge_work/improvement/experiment.mjs embodied_forge_work/improvement/run
```

These commands test, pause after one evaluation, then resume the same bounded
run. Do not edit source between invocations. Inspect `run/preregistration.json`,
`run/results.json` and independent evidence. Separate reproductions need a new
directory and their own resource accounting. This delivered run stops after two
generations. Focused tests account for a separate 113 attempted core ticks.
