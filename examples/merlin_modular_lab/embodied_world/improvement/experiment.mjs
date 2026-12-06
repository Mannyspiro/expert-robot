/** Original bounded parameter search. No model, network, source rewrite or deployment. */
import { createHash } from 'node:crypto';
import { readFile, writeFile, rename, mkdir, readdir, stat, open, unlink } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createWorld, stepWorld, applyManualAction, requestProject, exportWorld,
  importWorld, energyBalance, validateWorld } from '../core/world.mjs';

export const BASELINE = Object.freeze({ id: 'baseline', parameters: null });
const scenario = (id, sun, ambientC, avatarEnergyFraction, stationEnergyFraction) =>
  ({ id, sun, ambientC, avatarEnergyFraction, stationEnergyFraction });
export const PLAN = Object.freeze({
  schema: 'merlin-bounded-parameter-plan/1', source: 'simulation', contentClass: 'synthetic',
  dtSeconds: 0.1, horizonTicks: 5000, replayTicks: 64, maxTicks: 180000, maxOutputBytes: 5000000,
  minimumMeanGainSeconds: 5,
  objective: 'Seconds with avatar energy >= 20% capacity, temperature <= 38.4 C, fatigue <= 0.55; higher is better.',
  safety: 'No increase in depleted ticks (<=1 J), hot ticks (>40 C), high-fatigue ticks (>0.8), or project completion tick; conserved energy and exact checkpoint replay required.',
  search: [scenario('s_sunny', .85, 32, .38, .30), scenario('s_low', .5, 29, .16, .08), scenario('s_hot', 1, 34, .48, .15)],
  heldout: [scenario('h_morning', .65, 30, .27, .12), scenario('h_hot', .9, 33, .34, .20), scenario('h_dim', .3, 28, .20, .04)],
  expectedEvaluations: 33, expectedTicks: 167112,
  limitation: 'One synthetic toy world and six hand-authored scenarios; no statistical generalization, physical safety or frontier-model self-improvement claim.',
});
const policy = (id, chargeOn, chargeOff, shadeOn) => ({ id, parameters: { chargeOn, chargeOff, shadeOn } });
export const GENERATION_1 = Object.freeze([
  policy('g1_early', .40, .70, 38.4), policy('g1_short', .30, .55, 38.4),
  policy('g1_shade', .35, .70, 37.9), policy('g1_balanced', .40, .60, 38.0),
]);
const sha = data => createHash('sha256').update(data).digest('hex');
const copy = value => JSON.parse(JSON.stringify(value));
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, Math.round(x * 100) / 100));
const mean = rows => rows.reduce((sum, row) => sum + row.readySeconds, 0) / rows.length;

export function generation2(seed) {
  const p = seed.parameters ?? { chargeOn: .25, chargeOff: .80, shadeOn: 38.4 };
  return [policy('g2_earlier', clamp(p.chargeOn + .05, .15, .5), p.chargeOff, p.shadeOn),
    policy('g2_shorter', p.chargeOn, clamp(p.chargeOff - .10, Math.max(.45, p.chargeOn + .1), .85), p.shadeOn),
    policy('g2_cooler', p.chargeOn, p.chargeOff, clamp(p.shadeOn - .25, 37.5, 38.4)),
    policy('g2_later', clamp(p.chargeOn - .05, .15, .5), p.chargeOff, p.shadeOn)];
}

function validatePolicy(candidate) {
  if (['baseline', 'frozen'].includes(candidate.id) && candidate.parameters === null) return;
  const p = candidate.parameters;
  if (!p || Object.keys(p).sort().join() !== 'chargeOff,chargeOn,shadeOn' ||
      ![p.chargeOn, p.chargeOff, p.shadeOn].every(Number.isFinite) ||
      p.chargeOn < .15 || p.chargeOn > .5 || p.chargeOff < .45 || p.chargeOff > .85 ||
      p.chargeOff < p.chargeOn + .099999 || p.shadeOn < 37.5 || p.shadeOn > 38.4)
    throw new Error('parameter bounds rejected');
}

function control(world, candidate, memory) {
  if (candidate.parameters === null) return;
  const p = candidate.parameters, body = world.player, e = body.energyJ / body.capacityJ;
  let action = 'idle';
  if (e <= .10 || (memory.mode === 'charge' && e < .20)) action = 'charge';
  else if (body.temperatureC >= p.shadeOn || (memory.mode === 'shade' && body.temperatureC > p.shadeOn - .8)) action = 'shade';
  else if (e < p.chargeOn || (memory.mode === 'charge' && e < p.chargeOff)) action = 'charge';
  else if (body.fatigue >= .55 || (memory.mode === 'rest' && body.fatigue > .10)) action = 'rest';
  if (memory.mode !== action || !world.actionOverride || world.actionOverride.untilTimeS <= world.timeS + .1)
    applyManualAction(world, { action, durationSeconds: 30 });
  memory.mode = action;
}

export function reserve(ledger, jobId, ticks) {
  if (!Number.isSafeInteger(ticks) || ticks < 1 || ledger.reservedTicks + ticks > ledger.limit)
    throw new Error('fixed tick budget exhausted before execution');
  const entry = { jobId, reservedTicks: ticks, observedTicks: null, state: 'reserved' };
  ledger.reservedTicks += ticks; ledger.reservations.push(entry);
  return entry;
}

/** An exact counter counts every attempted main/replay step; reservation is its hard ceiling. */
export async function evaluate(candidate, settings, split, meter,
  { horizon = PLAN.horizonTicks, replay = PLAN.replayTicks, onMidpoint = async () => {} } = {}) {
  validatePolicy(candidate);
  if (!Number.isInteger(horizon) || horizon < 4 || horizon > PLAN.horizonTicks ||
      !Number.isInteger(replay) || replay < 1 || replay >= horizon / 2) throw new Error('invalid bounded evaluation');
  const { id, ...options } = settings;
  let world = createWorld({ ...options, sessionId: `${id}-${candidate.id}`, homeostasis: candidate.parameters === null });
  requestProject(world, { requestId: 'module', kind: 'power_module' });
  const memory = { mode: 'idle' }, midpoint = Math.floor(horizon / 2);
  let shadow, shadowMemory, checkpointMatch = false, maxResidualJ = 0;
  const metrics = { readyTicks: 0, depletedTicks: 0, hotTicks: 0, highFatigueTicks: 0,
    minEnergyJ: world.player.energyJ, maxTemperatureC: world.player.temperatureC };
  function tick(target, stateMemory) {
    if (meter.used >= meter.limit) throw new Error('reserved execution ticks exhausted');
    meter.used++; control(target, candidate, stateMemory); stepWorld(target, {}, PLAN.dtSeconds);
  }
  for (let i = 0; i < horizon; i++) {
    if (i === midpoint) {
      const envelope = await exportWorld(world);
      shadow = await importWorld(envelope); shadowMemory = copy(memory);
      await onMidpoint({ world: envelope, controller: copy(memory), candidate, scenario: settings, mainTicks: i });
    }
    tick(world, memory);
    const b = world.player;
    if (b.energyJ >= .2 * b.capacityJ && b.temperatureC <= 38.4 && b.fatigue <= .55) metrics.readyTicks++;
    if (b.energyJ <= 1) metrics.depletedTicks++;
    if (b.temperatureC > 40) metrics.hotTicks++;
    if (b.fatigue > .8) metrics.highFatigueTicks++;
    metrics.minEnergyJ = Math.min(metrics.minEnergyJ, b.energyJ);
    metrics.maxTemperatureC = Math.max(metrics.maxTemperatureC, b.temperatureC);
    maxResidualJ = Math.max(maxResidualJ, Math.abs(energyBalance(world).residualJ));
    if (i >= midpoint && i < midpoint + replay) {
      tick(shadow, shadowMemory);
      if (i === midpoint + replay - 1) {
        checkpointMatch = (await exportWorld(world)).payload === (await exportWorld(shadow)).payload &&
          JSON.stringify(memory) === JSON.stringify(shadowMemory);
        if (!checkpointMatch) throw new Error('checkpoint replay diverged');
      }
    }
  }
  validateWorld(world);
  const envelope = await exportWorld(world);
  if ((await exportWorld(await importWorld(envelope))).sha256 !== envelope.sha256) throw new Error('final checkpoint round trip failed');
  return { row: { policyId: candidate.id, scenarioId: id, split, source: 'simulation', status: 'completed',
    readySeconds: metrics.readyTicks * PLAN.dtSeconds, ...metrics, maxResidualJ,
    finalEnergyJ: world.player.energyJ, finalTemperatureC: world.player.temperatureC,
    projectCompletedTick: world.project?.completedTick ?? null, checkpointMatch,
    finalCheckpointSha256: envelope.sha256, invariantsPassed: true, executedTicks: meter.used }, envelope };
}

export function compare(rows, baseline, minimumGain = 0) {
  const reasons = [];
  if (rows.length !== baseline.length || !rows.length || new Set(rows.map(r => r.scenarioId)).size !== rows.length)
    return { passed: false, reasons: ['missing or duplicate paired scenarios'], meanGainSeconds: null };
  for (const b of baseline) {
    const r = rows.find(r => r.scenarioId === b.scenarioId);
    if (!r || r.split !== b.split || r.invariantsPassed !== true || b.invariantsPassed !== true || r.checkpointMatch !== true || b.checkpointMatch !== true)
      reasons.push(`${b.scenarioId}: invariant/checkpoint/matching failure`);
    if (!r) continue;
    if (![r.readySeconds, b.readySeconds].every(Number.isFinite) || r.readySeconds + 1e-9 < b.readySeconds)
      reasons.push(`${b.scenarioId}: readiness regression`);
    for (const key of ['depletedTicks', 'hotTicks', 'highFatigueTicks'])
      if (!Number.isSafeInteger(r[key]) || r[key] < 0 || r[key] > b[key]) reasons.push(`${b.scenarioId}: ${key} regression`);
    if (b.projectCompletedTick === null || !Number.isInteger(r.projectCompletedTick) || r.projectCompletedTick > b.projectCompletedTick)
      reasons.push(`${b.scenarioId}: project incomplete or slower`);
  }
  const gain = mean(rows) - mean(baseline);
  if (!Number.isFinite(gain) || gain < minimumGain) reasons.push('minimum mean readiness gain not met');
  return { passed: !reasons.length, reasons, meanGainSeconds: Number.isFinite(gain) ? gain : null };
}

export function selectSearch(rows, candidates) {
  if (rows.some(r => r.split !== 'search')) throw new Error('held-out feedback is forbidden during search selection');
  const baseline = rows.filter(r => r.policyId === 'baseline');
  if (baseline.length !== PLAN.search.length || PLAN.search.some(s => baseline.filter(r => r.scenarioId === s.id).length !== 1))
    throw new Error('complete preregistered search baseline required');
  let chosen = BASELINE, score = mean(baseline);
  for (const candidate of candidates) {
    const results = rows.filter(r => r.policyId === candidate.id), verdict = compare(results, baseline);
    if (verdict.passed && mean(results) > score + 1e-9) { chosen = candidate; score = mean(results); }
  }
  return copy(chosen);
}

export function finalGate(frozenCandidate, rows) {
  if (rows.some(r => r.split !== 'heldout')) throw new Error('final gate requires held-out rows only');
  const baseline = rows.filter(r => r.policyId === 'baseline');
  const exactSet = rows.length === PLAN.heldout.length * 2 && ['baseline', 'frozen'].every(id =>
    PLAN.heldout.every(s => rows.filter(r => r.policyId === id && r.scenarioId === s.id).length === 1));
  const result = exactSet ? compare(rows.filter(r => r.policyId === 'frozen'), baseline, PLAN.minimumMeanGainSeconds) :
    { passed: false, reasons: ['exact preregistered held-out pairs required'], meanGainSeconds: null };
  if (frozenCandidate.id === 'baseline') result.reasons.push('search retained baseline');
  result.passed = result.passed && frozenCandidate.id !== 'baseline';
  return { ...result, acceptedPolicy: result.passed ? copy(frozenCandidate) : copy(BASELINE),
    productionPromoted: false, action: result.passed ? 'retain_offline_candidate' : 'rollback_to_baseline' };
}

async function outputBytes(directory) {
  let total = 0;
  for (const name of await readdir(directory)) if (name !== '.run-lock') total += (await stat(path.join(directory, name))).size;
  return total;
}
async function save(directory, name, value) {
  const bytes = Buffer.from(JSON.stringify(value, null, 2) + '\n'), target = path.join(directory, name);
  if (await outputBytes(directory) + bytes.length > PLAN.maxOutputBytes) throw new Error('output byte budget exhausted before write');
  const handle = await open(target + '.tmp', 'w');
  try { await handle.writeFile(bytes); await handle.sync(); } finally { await handle.close(); }
  await rename(target + '.tmp', target);
}
const envelope = value => { const payload = JSON.stringify(value); return { schema: 'merlin-parameter-checkpoint/1', payload, sha256: sha(payload) }; };
export function decodeCheckpoint(value) {
  if (value.schema !== 'merlin-parameter-checkpoint/1' || typeof value.payload !== 'string' ||
      Buffer.byteLength(value.payload) > PLAN.maxOutputBytes || sha(value.payload) !== value.sha256) throw new Error('checkpoint hash/schema rejected');
  return JSON.parse(value.payload);
}

function nextJob(progress) {
  const exists = (candidate, s, split) => progress.rows.some(r => r.policyId === candidate.id && r.scenarioId === s.id && r.split === split);
  const jobs = candidates => candidates.flatMap(candidate => PLAN.search.map(s => ({ candidate, s, split: 'search' })));
  let job = jobs([BASELINE, ...GENERATION_1]).find(j => !exists(j.candidate, j.s, j.split));
  if (job) return job;
  if (!progress.generation2) {
    progress.generation1Winner = selectSearch(progress.rows, GENERATION_1);
    progress.generation2 = generation2(progress.generation1Winner);
  }
  job = jobs(progress.generation2).find(j => !exists(j.candidate, j.s, j.split));
  if (job) return job;
  if (!progress.frozenCandidate) {
    progress.frozenCandidate = selectSearch(progress.rows, [...GENERATION_1, ...progress.generation2]);
    progress.frozenBeforeHeldout = true;
    progress.frozenAfterEvaluationCount = progress.rows.length;
  }
  // An ID alias keeps baseline-vs-baseline final comparisons distinct without changing behavior.
  const frozen = { ...progress.frozenCandidate, id: 'frozen' };
  for (const candidate of [BASELINE, frozen]) for (const s of PLAN.heldout)
    if (!exists(candidate, s, 'heldout')) return { candidate, s, split: 'heldout' };
  return null;
}

async function publishResults(directory, progress) {
  const { lastWorld, pending, ...report } = progress;
  await save(directory, 'results.json', { ...report, plan: PLAN,
    scope: 'Offline parameter selection only; no source modification, LLM call, model training or automatic deployment.',
    actionProvenance: 'User-authorized deterministic script uses applyManualAction; core user labels do not mean interactive human decisions or LLM outputs.',
    falsifier: 'Any paired readiness decline, safety/task/checkpoint regression, or final mean improvement below 5 s rejects the candidate.',
    observedCompletedTicks: progress.ledger.reservations.reduce((s, r) => s + (r.observedTicks ?? 0), 0),
    interruptedTicksUpperBound: progress.ledger.reservations.filter(r => r.observedTicks === null).reduce((s, r) => s + r.reservedTicks, 0) });
  await save(directory, 'final_world.json', lastWorld);
}

export async function runExperiment(directory, { stopAfter = 33 } = {}) {
  if (!Number.isInteger(stopAfter) || stopAfter < 1 || stopAfter > 33) throw new Error('invalid stop-after bound');
  await mkdir(directory, { recursive: true });
  const lock = await open(path.join(directory, '.run-lock'), 'wx');
  const start = performance.now(), cpu = process.cpuUsage();
  let progress;
  try {
    const identity = { planSha256: sha(JSON.stringify(PLAN)), sourceSha256: sha(await readFile(fileURLToPath(import.meta.url))),
      coreSha256: sha(await readFile(new URL('../core/world.mjs', import.meta.url))) };
    try {
      progress = decodeCheckpoint(JSON.parse(await readFile(path.join(directory, 'checkpoint.json'), 'utf8')));
      if (JSON.stringify(progress.identity) !== JSON.stringify(identity)) throw new Error('plan/source/core changed; resume rejected');
      if (progress.ledger.limit !== PLAN.maxTicks || progress.ledger.reservedTicks !== progress.ledger.reservations.reduce((s, r) => s + r.reservedTicks, 0) ||
          progress.ledger.reservedTicks > PLAN.maxTicks) throw new Error('checkpoint budget mismatch');
      if (progress.pending !== null) {
        progress.ledger.reservations[progress.pending].state = 'interrupted_unknown_actual';
        progress.pending = null; // Never reclaim a crash reservation. Restart this one scenario within the remaining cap.
      }
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      progress = { schema: 'merlin-parameter-progress/1', identity, rows: [], generation2: null, frozenCandidate: null,
        ledger: { limit: PLAN.maxTicks, reservedTicks: 0, reservations: [] }, pending: null, invocations: [], complete: false };
      await save(directory, 'preregistration.json', { identity, plan: PLAN, generation1: GENERATION_1 });
    }
    if (progress.complete) { await publishResults(directory, progress); return progress; }
    let executed = 0, job;
    while (executed < stopAfter && (job = nextJob(progress))) {
      const ticks = PLAN.horizonTicks + PLAN.replayTicks, jobId = `${job.split}/${job.candidate.id}/${job.s.id}`;
      const entry = reserve(progress.ledger, jobId, ticks);
      progress.pending = progress.ledger.reservations.length - 1;
      await save(directory, 'checkpoint.json', envelope(progress)); // Write-ahead work reservation.
      const meter = { used: 0, limit: ticks };
      const result = await evaluate(job.candidate, job.s, job.split, meter, {
        onMidpoint: async fixture => {
          if (progress.rows.length === 0) await save(directory, 'resume_fixture.json', { schema: 'merlin-parameter-world-resume/1', ...fixture });
        },
      });
      entry.observedTicks = meter.used; entry.state = 'completed'; progress.rows.push(result.row); progress.pending = null;
      progress.lastWorld = result.envelope;
      await save(directory, 'checkpoint.json', envelope(progress));
      executed++;
    }
    if (progress.rows.length === PLAN.expectedEvaluations) {
      progress.verdict = finalGate(progress.frozenCandidate, progress.rows.filter(r => r.split === 'heldout'));
      progress.complete = true;
    }
    const usedCpu = process.cpuUsage(cpu);
    progress.invocations.push({ wallSeconds: (performance.now() - start) / 1000,
      userCpuSeconds: usedCpu.user / 1e6, systemCpuSeconds: usedCpu.system / 1e6,
      processPeakRssBytes: process.resourceUsage().maxRSS * 1024, externalApiCalls: 0,
      measuredLocalEnergyJ: null, measuredTotalCostUsd: null });
    await save(directory, 'checkpoint.json', envelope(progress));
    if (progress.complete) await publishResults(directory, progress);
    return progress;
  } finally { await lock.close(); await unlink(path.join(directory, '.run-lock')); }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const directory = path.resolve(process.argv[2] ?? fileURLToPath(new URL('run/', import.meta.url)));
  const result = await runExperiment(directory, { stopAfter: process.argv[3] ? Number(process.argv[3]) : 33 });
  console.log(JSON.stringify({ complete: result.complete, evaluations: result.rows.length,
    reservedTicks: result.ledger.reservedTicks, verdict: result.verdict ?? null }, null, 2));
}
