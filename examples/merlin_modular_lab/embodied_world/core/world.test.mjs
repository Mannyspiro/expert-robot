import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  BUILD_STAGES, EXPORT_SCHEMA, MAX_DT_S, SPEC, applyManualAction, applyModelAction,
  createWorld, energyBalance, exportWorld, importWorld, ingestSensorSample,
  observe, requestProject, stepWorld, validateWorld,
} from './world.mjs';

const near = (actual, expected, tolerance = 1e-8) =>
  assert.ok(Math.abs(actual - expected) <= tolerance, `${actual} differs from ${expected}`);
const copy = value => JSON.parse(JSON.stringify(value));
function canonical(value) {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value && typeof value === 'object') return '{' + Object.keys(value).sort()
    .map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
  return JSON.stringify(value);
}
function rehash(state) {
  const payload = canonical(state);
  return { schema: EXPORT_SCHEMA, encoding: 'utf-8', payload,
    sha256: createHash('sha256').update(payload, 'utf8').digest('hex') };
}
function advanceUntil(state, predicate, maxTicks = 3000) {
  let ticks = 0;
  while (!predicate(state) && ticks++ < maxTicks) stepWorld(state, {}, MAX_DT_S);
  assert.ok(predicate(state), `condition did not hold within ${maxTicks} bounded ticks`);
  return state;
}
function runningProject() {
  const state = createWorld({ sessionId: 'test-session' });
  requestProject(state, { requestId: 'module-1', kind: 'power_module' });
  return state;
}

test('factories reject unsupported content and invalid scenario inputs', () => {
  for (const options of [{ sun: NaN }, { sun: 2 }, { ambientC: Infinity },
    { avatarEnergyFraction: -1 }, { homeostasis: 'yes' }, { contentClass: 'private' },
    { sessionId: '../secret' }]) assert.throws(() => createWorld(options));
  const state = createWorld();
  assert.equal(state.source, 'simulation');
  assert.equal(state.contentClass, 'synthetic');
  assert.equal(validateWorld(state), true);
});

test('movement normalizes diagonals and records user control', () => {
  const axis = createWorld({ homeostasis: false, avatarEnergyFraction: 1 });
  const diagonal = createWorld({ homeostasis: false, avatarEnergyFraction: 1 });
  stepWorld(axis, { move: { x: 1, z: 0 } }, 0.1);
  stepWorld(diagonal, { move: { x: 1, z: 1 } }, 0.1);
  near(axis.player.position.x, 0.2);
  near(Math.hypot(diagonal.player.position.x, diagonal.player.position.z - 9), 0.2);
  assert.equal(diagonal.player.goalSource, 'user');
});

test('circle collisions and world bounds prevent crossing and report contacts', () => {
  const state = createWorld({ homeostasis: false,
    obstacles: [{ id: 'test_wall', x: 1, z: 9, radiusM: 0.5 }] });
  for (let i = 0; i < 20; i++) stepWorld(state, { move: { x: 1, z: 0 } }, 0.1);
  assert.ok(state.player.position.x <= 1 - 0.5 - SPEC.avatarRadiusM);
  assert.ok(state.player.contacts.includes('test_wall'));
  state.player.position = { x: 23.6, z: 15 };
  stepWorld(state, { move: { x: 1, z: 0 }, run: true }, 0.1);
  near(state.player.position.x, 24 - SPEC.avatarRadiusM);
  assert.ok(state.player.contacts.includes('world_boundary'));
});

test('invalid steps reject before changing the state', () => {
  const state = createWorld(), before = JSON.stringify(state);
  for (const dt of [0, -1, NaN, Infinity, 0.10001]) assert.throws(() => stepWorld(state, {}, dt));
  for (const input of [{ move: { x: Infinity, z: 0 } }, { move: { x: 2, z: 0 } },
    { sun: -1 }, { ambientC: 51 }, { energyJ: 12000 }, { run: 'yes' }])
    assert.throws(() => stepWorld(state, input, 0.1));
  assert.equal(JSON.stringify(state), before);
});

test('no source and no initial reserve means no power, motion, or project work', () => {
  const state = createWorld({ sun: 0, avatarEnergyFraction: 0, stationEnergyFraction: 0 });
  const start = copy(state.player.position), botStart = state.bots.map(bot => copy(bot.position));
  requestProject(state, { requestId: 'unpowered', kind: 'power_module' });
  for (let i = 0; i < 100; i++) stepWorld(state, { move: { x: 1, z: 0 } }, 0.1);
  assert.deepEqual(state.player.position, start);
  assert.deepEqual(state.bots.map(bot => bot.position), botStart);
  assert.equal(state.project.survey.results.length, 0);
  assert.equal(state.project.survey.workJ, 0);
  assert.equal(state.lastFlow.loadDeliveredW, 0);
  assert.equal(state.lastFlow.wirelessDeliveredW, 0);
  assert.equal(state.energyLedger.bodyConsumedJ, 0);
  near(energyBalance(state).residualJ, 0);
});

test('wireless transfer debits the station, records losses, and obeys its ceiling', () => {
  const state = createWorld({ sun: 0, homeostasis: false, avatarEnergyFraction: 0.2,
    stationEnergyFraction: 0.5 });
  state.player.position = { ...state.pad.position };
  const body = state.player.energyJ, station = state.station.energyJ;
  stepWorld(state, {}, 0.1);
  near(state.lastFlow.wirelessInputW, 80);
  near(state.lastFlow.wirelessDeliveredW, 57.6);
  near(state.player.energyJ - body, 4.96);
  near(station - state.station.energyJ, 8.6);
  near(state.energyLedger.wirelessLossJ, 2.24);
  assert.ok(energyBalance(state).conserved);
});

test('full stores spill energy honestly and cannot overcharge', () => {
  const state = createWorld({ sun: 1, homeostasis: false, avatarEnergyFraction: 1,
    stationEnergyFraction: 1 });
  state.player.position = { ...state.pad.position };
  for (let i = 0; i < 300; i++) stepWorld(state, {}, 0.1);
  assert.ok(state.player.energyJ <= SPEC.avatarCapacityJ);
  assert.ok(state.station.energyJ <= SPEC.stationCapacityJ);
  assert.ok(state.energyLedger.overflowJ > 0);
  assert.ok(energyBalance(state).conserved);
  assert.equal(validateWorld(state), true);
});

test('temperature has inertia and shade affects heat without creating electrical energy', () => {
  const open = createWorld({ sun: 1, ambientC: 45, homeostasis: false });
  const shaded = createWorld({ sun: 1, ambientC: 45, homeostasis: false });
  shaded.player.position = { ...shaded.shade.position };
  stepWorld(open, {}, 0.1); stepWorld(shaded, {}, 0.1);
  assert.ok(open.player.temperatureC > 36.5 && open.player.temperatureC < 36.6);
  assert.ok(shaded.player.temperatureC < open.player.temperatureC);
  near(open.player.energyJ, shaded.player.energyJ);
  assert.ok(energyBalance(open).conserved && energyBalance(shaded).conserved);
});

test('homeostasis chooses charge, shade, and rest from declared state', () => {
  const low = createWorld({ avatarEnergyFraction: 0.1 });
  stepWorld(low, {}, 0.1); assert.equal(low.player.goal, 'charge');
  const hot = createWorld({ avatarEnergyFraction: 0.8 }); hot.player.temperatureC = 39;
  stepWorld(hot, {}, 0.1); assert.equal(hot.player.goal, 'shade');
  const tired = createWorld({ avatarEnergyFraction: 0.8 }); tired.player.fatigue = 0.7;
  stepWorld(tired, {}, 0.1); assert.equal(tired.player.goal, 'rest');
  assert.equal(tired.player.goalSource, 'baseline');
});

test('manual and model actions have distinct provenance and cannot inject energy', () => {
  const state = createWorld(), energy = state.player.energyJ;
  assert.throws(() => applyModelAction(state, { action: 'teleport' }));
  assert.throws(() => applyModelAction(state, { action: 'charge', energyJ: 500 }));
  assert.throws(() => applyManualAction(state, { action: 'rest', durationSeconds: 31 }));
  assert.equal(applyModelAction(state, { action: 'shade' }).source, 'model_proposal');
  assert.equal(state.events.at(-1).type, 'model_action_accepted');
  assert.equal(applyManualAction(state, { action: 'charge' }).source, 'user');
  assert.equal(state.events.at(-1).source, 'user');
  applyManualAction(state, { action: 'manual' });
  assert.equal(state.actionOverride, null);
  assert.equal(state.player.goalSource, 'user');
  assert.equal(state.player.energyJ, energy);
});

test('model overrides expire in simulated time and pause does not consume the lease', () => {
  const state = createWorld({ homeostasis: false });
  applyModelAction(state, { action: 'rest', durationSeconds: 1 });
  stepWorld(state, { paused: true }, 0.1);
  for (let i = 0; i < 100; i++) stepWorld(state, {}, 0.1);
  assert.equal(state.timeS, 0);
  assert.equal(state.actionOverride.action, 'rest');
  for (let i = 0; i < 12; i++) stepWorld(state, { paused: false }, 0.1);
  assert.equal(state.actionOverride, null);
  assert.equal(state.player.goalSource, 'baseline');
});

test('sensor ingestion is bounded, range-checked observation only', () => {
  const state = createWorld();
  const sample = { schema: 'merlin-sensor-sample/1', source: 'hardware_unverified',
    deviceId: 'probe-1', kind: 'ambient_temperature', value: 20, unit: 'C', sequence: 0 };
  const before = { energy: copy(state.energyLedger), player: copy(state.player), environment: copy(state.environment) };
  const record = ingestSensorSample(state, sample);
  assert.equal(record.source, 'hardware_unverified');
  assert.equal(record.effect, 'observation_only_no_control_or_energy_change');
  assert.deepEqual(state.energyLedger, before.energy);
  assert.deepEqual(state.player, before.player);
  assert.deepEqual(state.environment, before.environment);
  assert.throws(() => ingestSensorSample(state, sample), /stale/);
  for (const changes of [{ value: NaN }, { value: 81 }, { unit: 'F' },
    { source: 'hardware' }, { kind: 'energy', unit: 'J' }])
    assert.throws(() => ingestSensorSample(state, { ...sample, ...changes, sequence: 1 }));
  for (let i = 0; i < 20; i++) ingestSensorSample(state, { ...sample, deviceId: `probe-${i + 2}` });
  assert.equal(state.externalSensorSamples.length, 16);
  const observation = observe(state);
  assert.ok(Object.values(observation.sensors).every(sensor => sensor.source === 'simulation'));
  assert.ok(Buffer.byteLength(JSON.stringify(observation)) < 16384);
  assert.equal(observation.externalSensors[0].source, 'hardware_unverified');
});

test('bots travel, survey three sites, build three stages, and verify one idempotent artifact', () => {
  const state = runningProject(), start = state.bots.map(bot => copy(bot.position));
  const request = { requestId: 'module-1', kind: 'power_module' };
  assert.equal(requestProject(state, request), state.project);
  assert.throws(() => requestProject(state, { ...request, requestId: 'different' }), /one simulation project/);
  advanceUntil(state, s => s.project.status !== 'running');
  assert.equal(state.project.status, 'completed');
  state.bots.forEach((bot, i) => assert.notDeepEqual(bot.position, start[i]));
  assert.equal(state.project.survey.results.length, 3);
  assert.equal(state.events.filter(event => event.type === 'candidate_surveyed').length, 3);
  assert.deepEqual(state.events.filter(event => event.type === 'component_built')
    .map(event => event.data.component), BUILD_STAGES.map(stage => stage.name));
  assert.equal(state.artifacts.length, 1);
  assert.equal(state.projectReceipts.length, 1);
  assert.ok(state.constructions[0].active);
  assert.ok(state.artifacts[0].content.checks.every(check => check.passed));
  near(state.solar.totalAreaM2, SPEC.basePanelAreaM2 + SPEC.modulePanelAreaM2);
  requestProject(state, request);
  assert.equal(state.artifacts.length, 1);
  assert.ok(energyBalance(state).conserved);
  assert.equal(validateWorld(state), true);
});

test('constructed panel contributes only after verification and according to current sunlight', () => {
  const state = runningProject();
  advanceUntil(state, s => s.project.phase === 'verify');
  assert.equal(state.constructions[0].stages.panel, true);
  assert.equal(state.constructions[0].active, false);
  near(state.lastFlow.solarIncidentW, 0.85 * 1000 * SPEC.basePanelAreaM2);
  advanceUntil(state, s => s.project.status === 'completed');
  stepWorld(state, { sun: 1 }, 0.1);
  near(state.lastFlow.solarIncidentW, 1000 * (SPEC.basePanelAreaM2 + SPEC.modulePanelAreaM2));
  stepWorld(state, { sun: 0 }, 0.1);
  assert.equal(state.lastFlow.solarIncidentW, 0);
});

test('paused project keeps its exact work and energy, then resumes', () => {
  const state = runningProject();
  advanceUntil(state, s => s.project.phase === 'build');
  stepWorld(state, { paused: true }, 0.1);
  const paused = JSON.stringify(state);
  for (let i = 0; i < 100; i++) stepWorld(state, {}, 0.1);
  assert.equal(JSON.stringify(state), paused);
  stepWorld(state, { paused: false }, 0.1);
  assert.equal(state.paused, false);
  advanceUntil(state, s => s.project.status === 'completed');
});

test('mid-project checkpoint resumes to byte-identical output', async () => {
  const original = runningProject();
  advanceUntil(original, s => s.project.phase === 'build');
  const snapshot = await exportWorld(original), restored = await importWorld(snapshot);
  assert.equal((await exportWorld(restored)).sha256, snapshot.sha256);
  while (original.project.status === 'running') {
    stepWorld(original, {}, 0.1); stepWorld(restored, {}, 0.1);
  }
  assert.deepEqual(await exportWorld(original), await exportWorld(restored));
});

test('checksum mismatch, oversized payload, and rehashed invalid provenance fail import', async () => {
  const state = createWorld(), envelope = await exportWorld(state);
  await assert.rejects(importWorld({ ...envelope, payload: envelope.payload + ' ' }), /SHA-256/);
  await assert.rejects(importWorld({ ...envelope, payload: ' '.repeat(512 * 1024 + 1) }), /byte bound/);
  for (const [field, value] of [['source', 'hardware'], ['contentClass', 'private']]) {
    const invalid = copy(state); invalid[field] = value;
    await assert.rejects(importWorld(rehash(invalid)), /synthetic world/);
  }
  const noncanonical = JSON.stringify(state);
  await assert.rejects(importWorld({ ...envelope, payload: noncanonical,
    sha256: createHash('sha256').update(noncanonical).digest('hex') }), /canonical/);
});

test('rehashed orphan active module cannot create a solar source', async () => {
  const state = createWorld();
  state.constructions.push({ id: 'orphan:module', projectId: 'orphan', position: { x: 10, z: -6 },
    stages: { foundation: true, frame: true, panel: true }, active: true, panelAreaM2: SPEC.modulePanelAreaM2 });
  state.solar.totalAreaM2 += SPEC.modulePanelAreaM2;
  await assert.rejects(importWorld(rehash(state)), /orphan/);
});

test('checkpoint rejects enlarged pad, negative flow, and nonnumeric solar area', async () => {
  const mutations = [state => { state.pad.radiusM = 1e9; },
    state => { state.lastFlow.wirelessDeliveredW = -1; },
    state => { state.solar.totalAreaM2 = '0.45'; },
    state => { delete state.solar.totalAreaM2; }];
  for (const mutate of mutations) {
    const state = createWorld(); mutate(state);
    await assert.rejects(importWorld(rehash(state)));
  }
});

test('build and verify checkpoints require their reciprocal construction', async () => {
  const state = runningProject();
  for (const phase of ['build', 'verify']) {
    advanceUntil(state, s => s.project.phase === phase);
    const invalid = copy(state); invalid.constructions = []; invalid.project.constructionId = null;
    await assert.rejects(importWorld(rehash(invalid)), /requires its construction/);
  }
});

test('bounded event ring preserves validated monotonic identities and source labels', async () => {
  const state = createWorld();
  for (let i = 0; i < 150; i++) applyManualAction(state, { action: i % 2 ? 'rest' : 'idle' });
  assert.equal(state.events.length, 128);
  assert.equal(state.eventCounter, 151);
  const restored = await importWorld(await exportWorld(state));
  assert.deepEqual(restored.events, state.events);
});
