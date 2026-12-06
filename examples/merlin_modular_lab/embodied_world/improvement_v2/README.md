# A separately preregistered parameter experiment

## Recorded outcome

The single approved run retained the baseline. Every development case scored
600/600 ready seconds for both the baseline and all three candidates: there was
no development headroom or learning signal. The fixed selection rule froze the
baseline after 12 evaluations, before the final cases. Those final cases averaged
592.9333 ready seconds for both baseline and frozen baseline. Their 7.0667-second
deficit made the 1-second required gain feasible, but measured gain was zero.
No nonbaseline controller was evaluated on final cases and no improvement was
demonstrated. Seeds, candidates and gates stayed unchanged.

The experiment consumed 109,152 core/replay ticks, plus 113 author-test ticks.
Five focused tests passed. Its two pause/resume invocations measured 0.84939162
seconds wall time, 1.512686 seconds CPU and 106,356,736 bytes peak process RSS;
run artifacts occupy 75,945 bytes. All 18 energy and checkpoint checks passed.
See `VERIFICATION.json` and the final independent review for scope and accounting.

## Registered design

V2 uses the unchanged real world core. V1 is explicit prior evidence: its earlier
shade controller is one candidate, its second generation added no measured gain,
and its final threshold exceeded available headroom. V2 does not reuse those
scenarios as fresh tests or retune after its final results.

`PREREGISTRATION.json` and `preregister.mjs` are written once before simulation.
Three development and three final cases come from separate fixed seeds
2026120601 and 2026120602. The exact hash-based draws, initial energy/light/ambient
ranges and sunlight-interruption timings are recorded. There is no calibration
run. An interruption removes sunlight, while stored energy may still power loads.

Three candidates differ only in bounded charge/shade thresholds. The unchanged
built-in homeostasis is the baseline. Twelve development evaluations select one
candidate, which is persisted before any final case. Six final evaluations then
compare the frozen choice with the baseline. The controller uses supported manual
action enums under user authorization; no LLM makes a decision or changes source.

## Feasible gate, honest outcome

Ready seconds require energy >=20%, toy temperature <=38.4 C and fatigue <=0.55.
Let D be the baseline's mean unready seconds and G be the mean improvement.
Acceptance requires **G >= max(1 second, 10% of D)**. A missing/invalid baseline or
D<1 second is **not assessable**, never a pass. When D>=1, the target cannot exceed
the theoretical headroom. It may still be unattainable by these controllers.

Every case must also avoid readiness, depleted-energy, high-temperature,
high-fatigue and project-completion regressions. Energy conservation, core
validation and exact checkpoint continuation must hold. Rejection or
non-assessability retains actual baseline parameters. Passing retains an offline
candidate only; no UI/global policy/production change follows automatically.

## Work and recovery

Eighteen 600-second cases at 0.1 seconds per tick plus 64 replay ticks each cost
**109,152 planned core ticks**. Experiment reservations cap at 128,000; author
tests and independent review each receive at most 1,000 more ticks, for a combined
130,000 cap. Unknown crash work is conservatively charged and never reclaimed.
The 5 MB output cap includes transient replacements. A single local writer
checkpoints completed evaluations and source/plan/core identities. Controlled
pause/resume skips completed work; interrupted cases restart only within budget.

Each evaluation imports a midpoint world plus controller memory and compares 64
ticks with uninterrupted execution. This is actual core continuation, not a
fabricated progress estimate. A last candidate-world checkpoint remains evidence,
not a promoted live state. Hashes detect changed bytes, not hostile whole-store
rollback. Remove a stale lock only after confirming the earlier process ended.

The runner requires a matching independent `DESIGN_REVIEW.json` approval before
any world reset or step. Only after that approval:

```sh
node --test embodied_forge_work/improvement_v2/experiment.test.mjs
node embodied_forge_work/improvement_v2/experiment.mjs embodied_forge_work/improvement_v2/run 1
node embodied_forge_work/improvement_v2/experiment.mjs embodied_forge_work/improvement_v2/run
```

The deliberate pause is between completed evaluations. Tests use a separate tiny
fixture, not final cases, and consume 113 attempted core ticks per invocation.
Measured wall/CPU/process RSS and stored bytes accompany results; total cost and
local electricity remain unknown. No network, APIs, models, dependency downloads,
hardware or paid compute are used. This is threshold adaptation in one synthetic
simulator, not recursive frontier-model self-improvement.
