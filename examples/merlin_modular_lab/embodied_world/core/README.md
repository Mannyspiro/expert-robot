# Merlin embodied world simulation core

This is a small, dependency-free deterministic simulation for the original 48 × 48 meter Sonoran world. It supplies horizontal movement, collision approximations, electrical accounting, a thermal accumulator, bounded actions and observations, and a visible three-bot survey/build/verify sequence. It performs no model calls, network requests, hardware control, or production scheduling.

The core runs as the same ES module in a current browser and Node. Rendering, terrain grounding, avatar animation, UI controls, native model proposals, and canonical Forge storage are integrations outside this folder.

## Run the checks

From this folder:

```sh
node --test world.test.mjs
node benchmark.mjs
node demo.mjs
```

Node 24.22.3 was used for the included local verification. The tests cover conservation, zero-source behavior, normalization/collision, source labels, the full construction workflow, deterministic checkpoint recovery, and the concrete malformed-checkpoint cases from independent review. `benchmark_results.json` records one bounded local sample for an idle world and one for a world with a project. Its memory measurement includes the Node runtime. Browser/renderer memory, GPU use, host electricity, model resource use, monetary cost, and real apparatus performance are not measured.

`demo.mjs` writes a deterministic completed-project `demo_checkpoint.json` for session `forge-demo-v1`, with no external sensor samples. `demo_results.json` records actual local wall/CPU/RSS alongside separately labeled simulated time, energy, and completion counts. The checkpoint is reproducible; machine timings can vary.

## Minimal usage

```js
import {
  createWorld, stepWorld, observe, requestProject,
  applyManualAction, applyModelAction, exportWorld, importWorld,
} from './world.mjs';

let world = createWorld({
  sessionId: 'public-demo-1',
  avatarEnergyFraction: 0.38,
  stationEnergyFraction: 0.30,
});

requestProject(world, { requestId: 'module-1', kind: 'power_module' });
stepWorld(world, { move: { x: 0, z: -1 } }, 0.1);
applyManualAction(world, { action: 'charge', durationSeconds: 10 });

// Call only for a separately obtained, explicitly accepted model proposal.
applyModelAction(world, { action: 'shade', durationSeconds: 10 });
const observation = observe(world);

const checkpoint = await exportWorld(world);
world = await importWorld(checkpoint);
```

`stepWorld` mutates the given state and returns it. Its timestep must be finite, greater than zero, and at most 0.1 seconds. A renderer should run fixed bounded steps from an accumulator; a larger visual speed means more bounded steps. An oversized step is rejected. The simulation does not consult wall-clock time or random numbers. Pause stops simulated time, energy consumption, work, movement, and action-expiry clocks.

`createWorld` accepts the options documented in `schema.json`. The only way to select starting battery reserves is an explicit new scenario. There is no action or sensor route that injects stored energy during a run. The source/content-class labels are structural declarations for this synthetic format; they are not a private-content detector or proof of external qualification.

## Coordinates and renderer contract

Positions and velocities use XZ meters and meters per second, with the world spanning −24 to +24 on each horizontal axis. The renderer supplies visual Y from its actual terrain. The player begins at `(0, 9)`; the pad is at `(6, 4)`; the station is at `(8, 4)`; the accessible shade target is `(2, −1)` beneath a canopy centered at the origin. Circle obstacles represent the pavilion pedestal, columns, benches, and station. These approximations are exported in `state.obstacles`; a caller may supply an explicit bounded collision map at scenario creation.

Primary rendering paths are:

| Path | Meaning |
|---|---|
| `player.position`, `player.velocity` | Horizontal avatar motion |
| `player.energyJ`, `temperatureC`, `fatigue` | Electrical reserve and declared toy internal state |
| `player.goal`, `goalSource` | Current intent and whether it came from baseline, user, or model proposal |
| `environment.sun`, `ambientC` | Scenario controls |
| `station.energyJ`, `lastFlow`, `energyLedger` | Buffer, actual previous-step power, cumulative energy |
| `bots[]` | Surveyor, builder, verifier position, mode, target, work |
| `project` | Current/latest sequence, phase, survey results, assembly progress |
| `constructions[]` | Actual foundation/frame/panel stage booleans and activation |
| `artifacts[]`, `projectReceipts[]`, `events[]` | Simulated outputs, terminal receipts, bounded event history |
| `actionOverride` | Temporary accepted user/model intent, or null |

Movement normalizes diagonal input, clamps the world boundary, and slides along circular collision approximations. Navigation is deterministic bounded grid search. Ground slope, rigid-body dynamics, inter-bot collision, real occlusion, battery chemistry, and radio-field physics are outside this model.

## Electrical and thermal assumptions

All parameters in exported `SPEC` are toy design assumptions. They are not a measurement or recommendation for real equipment. The base panel area is 0.45 m² and each constructed panel is 0.35 m². At `sun = 1`, incident irradiance is assumed to be 1,000 W/m². Panel conversion is 22%, controller efficiency is 90%, and pad transfer efficiency is 72% with an 80 W station-input ceiling. The station starts with the explicitly selected reserve and holds at most 20,000 J; the avatar holds at most 12,000 J.

The station allocates energy to the base load, bot loads, and then the pad. Bot actuation is supplied by an ideal station-backed bus for this simulation. It does not represent independently powered robots or remotely transmitted energy. The pad is a distance-gated transfer abstraction with an explicit loss term. Excess solar input is recorded as overflow instead of exceeding capacity. No source and no stored reserve means no supplied energy, locomotion, or construction work.

The cumulative operational ledger checks:

```text
initial stored energy + incident solar energy
  = current avatar and station storage
    + panel loss + controller loss + overflow
    + delivered station loads + wireless loss + avatar consumption
```

`energyBalance()` reports the residual and tolerance check. The body temperature follows finite thermal inertia, assumed solar heating, and exchange with ambient temperature. Thermal exchange is a separate model and cannot generate electrical energy. Temperature and fatigue are numerical state, not subjective sensation or biological validation.

The baseline homeostasis controller seeks shade when hot, charge when reserve is low, and rest when the activity accumulator is high. Hysteresis avoids immediately reversing these intentions. The fixed priority and thresholds are visible in source; no model is needed for this behavior.

## Actual simulated bot workflow

Only one bounded project kind exists: `power_module`. It has deterministic IDs derived from `sessionId` and `requestId`. Repeating the request ID returns the existing state/receipt and cannot generate a second output. One project runs at a time, and a session retains at most eight terminal requests; there is no separate production queue.

1. The surveyor travels to three declared candidates and consumes 12 J of supplied work at each. It records clearance, a reference-sun electrical estimate, and a declared cable-distance penalty. This is a site-selection heuristic, not engineering validation.
2. The builder travels to the selected site and assembles foundation, frame, and panel using 64 J, 96 J, and 80 J of supplied work. Each completed stage changes the actual world construction state and emits an event, so the renderer can show the assembly sequence.
3. The verifier travels to the site, consumes 18 J of supplied work, checks stage completion, placement clearance, the operational energy equation, and output uniqueness, then emits one source-labeled JSON artifact. The panel becomes active only after these checks. Future sunlight then supplies its generation.

Blocked navigation, unavailable sites, or failed checks produce an explicit failure receipt. Absent power leaves work pending. No elapsed wall-clock sleep is credited as progress. The output reports simulation-only checks; it is not LLM research or evidence that real construction is safe.

## Action and sensor boundaries

Actions accept only `charge`, `shade`, `rest`, `idle`, or `manual`, with a duration of 1–30 simulated seconds. Unknown fields, positions, energy amounts, arbitrary code, and unsupported actions are rejected. Manual UI buttons must call `applyManualAction`; its receipt/events have `source: 'user'`. Separately obtained and explicitly accepted model proposals call `applyModelAction` and retain `source: 'model_proposal'`. `manual` immediately clears any temporary override.

`observe()` returns at most 16 KiB. Generated light, contact, temperature, velocity and energy observations each have `source: 'simulation'`. Ground contact means the avatar is on this model's flat movement plane, not a hardware contact measurement.

`ingestSensorSample` accepts a strict `merlin-sensor-sample/1` object:

```js
{
  schema: 'merlin-sensor-sample/1',
  source: 'hardware_unverified', // or 'simulation'
  deviceId: 'probe-1',
  kind: 'ambient_temperature', // also light, contact, velocity
  value: 22,
  unit: 'C',
  sequence: 1,
}
```

The adapter requires finite declared ranges/units and increasing per-device/kind sequence numbers. It retains at most 16 current records. Every ingested sample is explicitly unverified observation-only data. Even a valid external temperature sample cannot change ambient/body temperature, control intent, position, or electrical storage. No qualified hardware route exists. A model prompt integration should either omit these external records or handle their distinct source label explicitly.

## Checkpoints and canonical Forge handoff

`exportWorld` deeply validates the state and returns:

```js
{
  schema: 'merlin-embodied-export/1',
  encoding: 'utf-8',
  payload: 'exact canonical JSON text of the world state',
  sha256: 'lowercase SHA-256 of the exact payload UTF-8 bytes',
}
```

The payload uses sorted object keys, compact JSON, and finite numbers, with arrays retained in order. The digest is provided by standard Web Crypto. Other languages must hash the exact payload bytes instead of parsing and reserializing floats. Export/import require an environment with Web Crypto SHA-256, such as the tested Node runtime or a secure browser context.

Import rejects payloads over 512 KiB, checksum mismatch, noncanonical JSON, unsupported provenance/schema, invalid nested ranges, changed fixed physical constants, inconsistent energy, and broken project/construction/receipt/artifact relationships. A mid-project checkpoint followed by the same steps reproduces an identical final payload. The hash detects byte changes; it does not authenticate the author or prove that a self-consistent synthetic history happened externally.

The Forge integration should store this envelope plus the existing `artifacts[]` through the repository's canonical `VirtualRepository` API. This core does not add a competing database, cloud authority, scheduler, or production executor. Events are a bounded recent history, while terminal receipts and artifacts preserve the small session's completed outputs.
