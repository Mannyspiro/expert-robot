import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { PROTOCOL as P, BASELINE, CANDIDATES, constructScenarios } from './preregister.mjs';
import { finalGate, selectDevelopment, evaluate, decode } from './experiment.mjs';
import { reserve } from '../improvement/experiment.mjs';
import { importWorld } from '../core/world.mjs';

const row = (policyId, scenarioId, readySeconds, extra = {}) => ({ policyId, scenarioId,
  readySeconds, readyTicks: readySeconds * 10, source: 'simulation', split: 'final', status: 'completed',
  horizonTicks: 6000, executedTicks: 6064, invariantsPassed: true, checkpointMatch: true,
  minEnergyJ: 2000, finalEnergyJ: 4000, maxTemperatureC: 37, finalTemperatureC: 36,
  maxAbsoluteEnergyResidualJ: 0, interruptionTicks: 900,
  depletedTicks: 0, hotTicks: 0, highFatigueTicks: 0, projectCompletedTick: 934, ...extra });
const pairs = (baseline, candidate) => P.final.flatMap(s =>
  [row('baseline', s.id, baseline), row('frozen', s.id, candidate)]);

test('relative/absolute gate is feasible; zero, insufficient or invalid headroom is not assessable', () => {
  for (const deficit of [0, .5, 1, 10, 100, 600]) {
    const result = finalGate(CANDIDATES[0], pairs(600 - deficit, 600));
    assert.equal(result.assessable, deficit >= 1);
    assert.equal(result.passed, deficit >= 1);
    if (result.assessable) assert.ok(result.requiredMeanGainSeconds <= deficit);
    else assert.deepEqual(result.acceptedPolicy, BASELINE);
  }
  const invalid = pairs(500, 520); invalid[0].readySeconds = NaN;
  assert.equal(finalGate(CANDIDATES[0], invalid).decision, 'not_assessable_keep_baseline');
  assert.equal(finalGate(CANDIDATES[0], pairs(500, 509)).passed, false);
  assert.equal(finalGate(CANDIDATES[0], pairs(500, 510)).passed, true);
});

test('complete final pairs and every per-case safety/task/score/checkpoint constraint gate retention', () => {
  for (const change of [{ readySeconds: 499 }, { depletedTicks: 1 }, { hotTicks: 1 },
    { highFatigueTicks: 1 }, { projectCompletedTick: 935 }, { projectCompletedTick: null },
    { checkpointMatch: false }, { invariantsPassed: false }, { readyTicks: 1 }, { finalEnergyJ: Infinity }]) {
    const data = pairs(500, 550); Object.assign(data[1], change);
    if ('readySeconds' in change) data[1].readyTicks = change.readySeconds * 10;
    const result = finalGate(CANDIDATES[0], data);
    assert.equal(result.passed, false); assert.deepEqual(result.acceptedPolicy, BASELINE);
    assert.equal(result.productionPromoted, false);
  }
  const data = pairs(500, 550);
  for (const bad of [data.slice(0, 2), [...data, data[0]], [...data.slice(0, 5), data[1]]])
    assert.equal(finalGate(CANDIDATES[0], bad).passed, false);
  assert.equal(finalGate(BASELINE, data).passed, false);
  assert.equal(finalGate({ id: 'unregistered', parameters: null }, data).passed, false);
});

test('seeded construction and development selection remain independent of final outcomes', () => {
  assert.deepEqual(constructScenarios(2026120601, 'dev'), P.development);
  assert.deepEqual(constructScenarios(2026120602, 'final'), P.final);
  assert.notDeepEqual(P.development.map(s => s.initial), P.final.map(s => s.initial));
  const rows = P.development.flatMap(s => [row('baseline', s.id, 400, { split: 'development' }),
    row('prior_shade', s.id, 450, { split: 'development' })]);
  assert.equal(selectDevelopment(rows).id, 'prior_shade');
  assert.throws(() => selectDevelopment([...rows, row('energy_buffer', 'final_1', 600)]), /final data/);
});

test('budget counts replay and never reclaims crash reservations; checkpoint corruption is rejected', () => {
  const b = P.budget, ledger = { limit: b.maximumExperimentTicks, reservedTicks: 0, reservations: [] };
  const cost = b.horizonTicks + b.replayTicksPerEvaluation;
  for (let i = 0; i < 18; i++) reserve(ledger, `job${i}`, cost);
  assert.equal(ledger.reservedTicks, b.expectedExperimentTicks);
  for (let i = 0; i < 3; i++) reserve(ledger, `crash${i}`, cost).state = 'interrupted_unknown_actual';
  assert.throws(() => reserve(ledger, 'extra_retry', cost), /budget/);
  assert.equal(b.maximumExperimentTicks + b.authorTestTickAllowance + b.independentReviewTickAllowance, b.maximumCombinedCoreTicks);
  const payload = JSON.stringify({ ledger });
  const envelope = { schema: 'merlin-parameter-checkpoint/2', payload,
    sha256: createHash('sha256').update(payload).digest('hex') };
  assert.equal(decode(envelope).ledger.reservedTicks, ledger.reservedTicks);
  assert.throws(() => decode({ ...envelope, payload: payload + ' ' }), /checkpoint/);
});

test('actual core fixture respects interruption boundaries, conservation, exact resume and meter', async () => {
  // Independent tiny fixture, not a development or final scenario. Total test work:113 ticks.
  const fixture = { id: 'test_fixture', initial: { sun: .85, ambientC: 32,
    avatarEnergyFraction: .38, stationEnergyFraction: .30 },
    sunlightInterruption: { startTick: 30, durationTicks: 20, sun: 0 } };
  const meter = { used: 0, limit: 108 }; let middle;
  const output = await evaluate(BASELINE, fixture, 'test', meter,
    { horizon: 100, replay: 8, midpoint: async value => { middle = value; } });
  assert.equal(meter.used, 108); assert.equal(output.row.interruptionTicks, 20);
  assert.equal(output.row.checkpointMatch, true); assert.equal(output.row.invariantsPassed, true);
  assert.equal((await importWorld(middle.world)).tick, 50);
  await assert.rejects(importWorld({ ...middle.world, payload: middle.world.payload + ' ' }), /SHA-256/);
  await assert.rejects(evaluate(BASELINE, fixture, 'test', { used: 0, limit: 5 },
    { horizon: 20, replay: 2 }), /tick budget/);
});
