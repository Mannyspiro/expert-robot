import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { BASELINE, PLAN, GENERATION_1, generation2, reserve, evaluate, compare,
  selectSearch, finalGate, decodeCheckpoint } from './experiment.mjs';
import { importWorld } from '../core/world.mjs';

const row = (policyId, readySeconds, extra = {}) => ({ policyId, scenarioId: 'a', split: 'heldout', readySeconds,
  depletedTicks: 0, hotTicks: 0, highFatigueTicks: 0, projectCompletedTick: 900,
  checkpointMatch: true, invariantsPassed: true, ...extra });

test('held-out gate rolls back actual parameters on missing gain, safety, task or checkpoint regressions', () => {
  const candidate = GENERATION_1[0];
  const pairs = change => PLAN.heldout.flatMap(s => [row('baseline', 200, { scenarioId: s.id }),
    row('frozen', 230, { scenarioId: s.id, ...change })]);
  for (const change of [{ readySeconds: 203 }, { hotTicks: 1 }, { depletedTicks: 1 }, { highFatigueTicks: 1 },
    { checkpointMatch: false }, { invariantsPassed: false }, { projectCompletedTick: 901 },
    { projectCompletedTick: null }, { readySeconds: NaN }, { scenarioId: 'missing' }]) {
    const result = finalGate(candidate, pairs(change));
    assert.equal(result.passed, false); assert.deepEqual(result.acceptedPolicy, BASELINE);
    assert.equal(result.productionPromoted, false);
  }
  for (const bad of [pairs({}).slice(0, 2), [...pairs({}), row('other', 500)],
    [...pairs({}).slice(0, 5), pairs({})[0]]]) assert.equal(finalGate(candidate, bad).passed, false);
  const pass = finalGate(candidate, pairs({ readySeconds: 205 }));
  assert.equal(pass.passed, true); assert.deepEqual(pass.acceptedPolicy, candidate);
  assert.equal(pass.productionPromoted, false);
});

test('search cannot consume held-out rows; generation 2 is a deterministic bounded mutation', () => {
  const search = PLAN.search.flatMap(s => [row('baseline', 200, { split: 'search', scenarioId: s.id }),
    row('g1_early', 220, { split: 'search', scenarioId: s.id })]);
  assert.equal(selectSearch(search, GENERATION_1).id, 'g1_early');
  assert.throws(() => selectSearch([...search, row('g1_short', 9999)], GENERATION_1), /held-out/);
  assert.deepEqual(generation2(GENERATION_1[0]), generation2(GENERATION_1[0]));
  assert.equal(generation2(GENERATION_1[0]).length, 4);
  assert.equal(compare([], []).passed, false);
});

test('write-ahead reservation cannot reclaim interrupted work or exceed its fixed cap', () => {
  const ledger = { limit: 100, reservedTicks: 0, reservations: [] };
  reserve(ledger, 'first', 60).state = 'interrupted_unknown_actual';
  const resumed = JSON.parse(JSON.stringify(ledger));
  assert.throws(() => reserve(resumed, 'retry', 60), /budget/);
  reserve(resumed, 'small', 40);
  assert.equal(resumed.reservedTicks, 100); assert.throws(() => reserve(resumed, 'extra', 1), /budget/);
  assert.equal(PLAN.expectedTicks, 33 * (PLAN.horizonTicks + PLAN.replayTicks));
  assert.ok(PLAN.expectedTicks < PLAN.maxTicks);
});

test('actual unchanged core executes, counts replay work, resumes exact checkpoint and rejects corruption', async () => {
  let fixture;
  const meter = { used: 0, limit: 108 };
  const result = await evaluate(BASELINE, PLAN.search[0], 'search', meter,
    { horizon: 100, replay: 8, onMidpoint: async value => { fixture = value; } });
  assert.equal(meter.used, 108); assert.equal(result.row.executedTicks, 108);
  assert.equal(result.row.checkpointMatch, true); assert.equal(result.row.invariantsPassed, true);
  const world = await importWorld(fixture.world); assert.equal(world.tick, 50);
  await assert.rejects(importWorld({ ...fixture.world, payload: fixture.world.payload.replace('36.5', '96.5') + ' ' }), /SHA-256/);
  const payload = JSON.stringify({ ledger: { limit: 100, reservedTicks: 60 } });
  const checkpoint = { schema: 'merlin-parameter-checkpoint/1', payload,
    sha256: createHash('sha256').update(payload).digest('hex') };
  assert.equal(decodeCheckpoint(checkpoint).ledger.reservedTicks, 60);
  assert.throws(() => decodeCheckpoint({ ...checkpoint, payload: payload + ' ' }), /hash/);
  await assert.rejects(evaluate(BASELINE, PLAN.search[0], 'search', { used: 0, limit: 5 },
    { horizon: 20, replay: 2 }), /reserved execution/);
});
