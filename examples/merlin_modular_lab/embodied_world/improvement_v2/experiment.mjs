/** Bounded offline selection. The immutable protocol and independent review precede stepping. */
import { readFile, open, mkdir, readdir, stat, rename, unlink } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { PROTOCOL as P, BASELINE, CANDIDATES, digest } from './preregister.mjs';
import { reserve } from '../improvement/experiment.mjs';
import { createWorld, stepWorld, requestProject, applyManualAction, exportWorld,
  importWorld, energyBalance, validateWorld } from '../core/world.mjs';

const clone = value => JSON.parse(JSON.stringify(value));
const average = rows => rows.reduce((sum, row) => sum + row.readySeconds, 0) / rows.length;
const B = P.budget;

function controller(world, candidate, memory) {
  if (candidate.parameters === null) return;
  const p = candidate.parameters, body = world.player, fraction = body.energyJ / body.capacityJ;
  let action = 'idle';
  if (fraction <= .1 || (memory.mode === 'charge' && fraction < .2)) action = 'charge';
  else if (body.temperatureC >= p.shadeOn || (memory.mode === 'shade' && body.temperatureC > p.shadeOn - .8)) action = 'shade';
  else if (fraction < p.chargeOn || (memory.mode === 'charge' && fraction < p.chargeOff)) action = 'charge';
  else if (body.fatigue >= .55 || (memory.mode === 'rest' && body.fatigue > .1)) action = 'rest';
  if (memory.mode !== action || !world.actionOverride || world.actionOverride.untilTimeS <= world.timeS + .1)
    applyManualAction(world, { action, durationSeconds: 30 });
  memory.mode = action;
}

export async function evaluate(candidate, scenario, split, meter,
  { horizon = B.horizonTicks, replay = B.replayTicksPerEvaluation, midpoint = async () => {} } = {}) {
  if (!Number.isInteger(horizon) || horizon < 4 || horizon > B.horizonTicks ||
      !Number.isInteger(replay) || replay < 1 || replay >= horizon / 2) throw new Error('evaluation bounds rejected');
  const world = createWorld({ ...scenario.initial, sessionId: `${scenario.id}-${candidate.id}`,
    homeostasis: candidate.parameters === null });
  requestProject(world, { requestId: 'module', kind: 'power_module' });
  const memory = { mode: 'idle' }, middle = Math.floor(horizon / 2);
  let restored, restoredMemory, checkpointMatch = false;
  const metrics = { readyTicks: 0, depletedTicks: 0, hotTicks: 0, highFatigueTicks: 0,
    interruptionTicks: 0, minEnergyJ: world.player.energyJ, maxTemperatureC: world.player.temperatureC,
    maxAbsoluteEnergyResidualJ: 0 };
  const tick = (state, localMemory) => {
    if (meter.used >= meter.limit) throw new Error('reserved tick budget exhausted');
    meter.used++;
    const outage = scenario.sunlightInterruption;
    const interrupted = state.tick >= outage.startTick && state.tick < outage.startTick + outage.durationTicks;
    controller(state, candidate, localMemory);
    stepWorld(state, { sun: interrupted ? 0 : scenario.initial.sun }, B.dtSeconds);
    return interrupted;
  };
  for (let i = 0; i < horizon; i++) {
    if (i === middle) {
      const envelope = await exportWorld(world);
      restored = await importWorld(envelope); restoredMemory = clone(memory);
      await midpoint({ world: envelope, controller: clone(memory), candidate, scenario, mainTicks: i });
    }
    if (tick(world, memory)) metrics.interruptionTicks++;
    const body = world.player;
    if (body.energyJ >= .2 * body.capacityJ && body.temperatureC <= 38.4 && body.fatigue <= .55) metrics.readyTicks++;
    if (body.energyJ <= 1) metrics.depletedTicks++;
    if (body.temperatureC > 40) metrics.hotTicks++;
    if (body.fatigue > .8) metrics.highFatigueTicks++;
    metrics.minEnergyJ = Math.min(metrics.minEnergyJ, body.energyJ);
    metrics.maxTemperatureC = Math.max(metrics.maxTemperatureC, body.temperatureC);
    metrics.maxAbsoluteEnergyResidualJ = Math.max(metrics.maxAbsoluteEnergyResidualJ, Math.abs(energyBalance(world).residualJ));
    if (i >= middle && i < middle + replay) {
      tick(restored, restoredMemory);
      if (i === middle + replay - 1) {
        checkpointMatch = (await exportWorld(world)).payload === (await exportWorld(restored)).payload &&
          JSON.stringify(memory) === JSON.stringify(restoredMemory);
        if (!checkpointMatch) throw new Error('midpoint resume divergence');
      }
    }
  }
  validateWorld(world);
  const finalWorld = await exportWorld(world);
  if ((await exportWorld(await importWorld(finalWorld))).sha256 !== finalWorld.sha256) throw new Error('final checkpoint mismatch');
  return { world: finalWorld, row: { source: 'simulation', split, policyId: candidate.id, scenarioId: scenario.id,
    status: 'completed', horizonTicks: horizon, readySeconds: metrics.readyTicks * B.dtSeconds, ...metrics,
    finalEnergyJ: world.player.energyJ, finalTemperatureC: world.player.temperatureC,
    projectCompletedTick: world.project?.completedTick ?? null, invariantsPassed: true, checkpointMatch,
    checkpointSha256: finalWorld.sha256, executedTicks: meter.used } };
}

function completeSet(rows, ids) {
  return rows.length === ids.length && ids.every(id => rows.filter(r => r.scenarioId === id).length === 1);
}
function valid(row) {
  return row?.source === 'simulation' && row.status === 'completed' && row.invariantsPassed === true && row.checkpointMatch === true &&
    row.horizonTicks === B.horizonTicks && row.executedTicks === B.horizonTicks + B.replayTicksPerEvaluation &&
    Number.isInteger(row.readyTicks) && row.readyTicks >= 0 && row.readyTicks <= B.horizonTicks &&
    Number.isFinite(row.readySeconds) && row.readySeconds >= 0 && row.readySeconds <= 600 &&
    Math.abs(row.readySeconds - row.readyTicks * B.dtSeconds) <= 1e-9 &&
    Number.isInteger(row.projectCompletedTick) && row.projectCompletedTick > 0 && row.projectCompletedTick <= B.horizonTicks &&
    ['depletedTicks', 'hotTicks', 'highFatigueTicks', 'interruptionTicks'].every(k => Number.isInteger(row[k]) && row[k] >= 0 && row[k] <= B.horizonTicks) &&
    ['minEnergyJ', 'finalEnergyJ'].every(k => Number.isFinite(row[k]) && row[k] >= 0 && row[k] <= 12000) &&
    ['maxTemperatureC', 'finalTemperatureC'].every(k => Number.isFinite(row[k]) && row[k] >= -40 && row[k] <= 90) &&
    Number.isFinite(row.maxAbsoluteEnergyResidualJ) && row.maxAbsoluteEnergyResidualJ >= 0;
}
function regressions(candidateRows, baselineRows) {
  const reasons = [];
  if (!completeSet(candidateRows, baselineRows.map(r => r.scenarioId))) return ['missing, duplicate or extra candidate scenarios'];
  for (const baseline of baselineRows) {
    const row = candidateRows.find(r => r.scenarioId === baseline.scenarioId);
    if (!valid(row) || !valid(baseline) || row.split !== baseline.split) { reasons.push(`${baseline.scenarioId}: invalid paired evidence`); continue; }
    if (row.readySeconds + 1e-9 < baseline.readySeconds) reasons.push(`${baseline.scenarioId}: readiness regression`);
    for (const key of ['depletedTicks', 'hotTicks', 'highFatigueTicks'])
      if (row[key] > baseline[key]) reasons.push(`${baseline.scenarioId}: ${key} regression`);
    if (row.projectCompletedTick > baseline.projectCompletedTick) reasons.push(`${baseline.scenarioId}: project slower`);
  }
  return reasons;
}

export function selectDevelopment(rows) {
  if (rows.some(r => r.split !== 'development')) throw new Error('final data cannot guide development selection');
  const baseline = rows.filter(r => r.policyId === 'baseline');
  if (!completeSet(baseline, P.development.map(s => s.id)) || baseline.some(r => !valid(r))) return clone(BASELINE);
  let winner = BASELINE, score = average(baseline);
  for (const candidate of CANDIDATES) {
    const results = rows.filter(r => r.policyId === candidate.id);
    if (!regressions(results, baseline).length && average(results) > score + 1e-9) {
      winner = candidate; score = average(results);
    }
  }
  return clone(winner);
}

export function finalGate(frozen, rows) {
  const baseline = rows.filter(r => r.policyId === 'baseline');
  const candidate = rows.filter(r => r.policyId === 'frozen');
  const result = { decision: 'not_assessable_keep_baseline', assessable: false, passed: false,
    baselineUnreadyMeanSeconds: null, meanGainSeconds: null, deficitFractionRecovered: null,
    requiredMeanGainSeconds: null, acceptedPolicy: clone(BASELINE), productionPromoted: false, reasons: [] };
  if (![BASELINE, ...CANDIDATES].some(p => JSON.stringify(p) === JSON.stringify(frozen))) {
    result.reasons.push('unregistered frozen policy'); return result;
  }
  if (rows.some(r => r.split !== 'final') || !completeSet(baseline, P.final.map(s => s.id)) || baseline.some(r => !valid(r))) {
    result.reasons.push('missing or invalid preregistered final baseline'); return result;
  }
  const deficit = 600 - average(baseline);
  result.baselineUnreadyMeanSeconds = deficit;
  if (deficit < P.objective.absoluteMeanGainSeconds - 1e-9) {
    result.reasons.push('insufficient baseline headroom for one-second absolute improvement'); return result;
  }
  result.assessable = true; result.decision = 'reject_keep_baseline';
  result.requiredMeanGainSeconds = Math.max(P.objective.absoluteMeanGainSeconds, P.objective.baselineUnreadyFractionRecovered * deficit);
  if (rows.length !== P.final.length * 2 || !completeSet(candidate, P.final.map(s => s.id))) {
    result.reasons.push('exact preregistered final pairs required'); return result;
  }
  result.reasons = regressions(candidate, baseline);
  if (candidate.every(r => valid(r))) {
    result.meanGainSeconds = average(candidate) - average(baseline);
    result.deficitFractionRecovered = result.meanGainSeconds / deficit;
    if (result.meanGainSeconds + 1e-9 < result.requiredMeanGainSeconds) result.reasons.push('predeclared deficit-recovery/absolute-gain target not met');
  }
  if (frozen.id === 'baseline') result.reasons.push('development retained baseline');
  if (!result.reasons.length) {
    result.passed = true; result.decision = 'retain_offline_candidate'; result.acceptedPolicy = clone(frozen);
  }
  return result;
}

async function size(directory) {
  let bytes = 0;
  for (const name of await readdir(directory)) if (name !== '.lock') bytes += (await stat(path.join(directory, name))).size;
  return bytes;
}
async function save(directory, name, object) {
  const bytes = Buffer.from(JSON.stringify(object, null, 2) + '\n');
  if (await size(directory) + bytes.length > B.maximumRetainedOutputBytes) throw new Error('output cap before write');
  const target = path.join(directory, name), handle = await open(target + '.tmp', 'w');
  try { await handle.writeFile(bytes); await handle.sync(); } finally { await handle.close(); }
  await rename(target + '.tmp', target);
}
const encode = object => { const payload = JSON.stringify(object); return { schema: 'merlin-parameter-checkpoint/2', payload, sha256: digest(payload) }; };
export function decode(value) {
  if (value.schema !== 'merlin-parameter-checkpoint/2' || typeof value.payload !== 'string' ||
      Buffer.byteLength(value.payload) > B.maximumRetainedOutputBytes || digest(value.payload) !== value.sha256) throw new Error('invalid experiment checkpoint');
  return JSON.parse(value.payload);
}

async function identityAndApproval() {
  const root = new URL('./', import.meta.url), prereg = await readFile(new URL('PREREGISTRATION.json', root));
  const declared = JSON.parse(prereg), { constructionSourceSha256, ...protocol } = declared;
  const source = await readFile(new URL('preregister.mjs', root));
  if (digest(source) !== constructionSourceSha256 || JSON.stringify(protocol) !== JSON.stringify(P)) throw new Error('immutable preregistration differs');
  const reviewBytes = await readFile(new URL('DESIGN_REVIEW.json', root)), review = JSON.parse(reviewBytes);
  if (review.decision !== 'approved_for_one_bounded_run' || review.preregistration_sha256 !== digest(prereg)) throw new Error('independent design approval required');
  const core = await readFile(new URL('../core/world.mjs', root));
  if (digest(core) !== P.coreSha256) throw new Error('core changed');
  const prior = await readFile(new URL(P.priorEvidence.results, root));
  if (digest(prior) !== P.priorEvidence.sha256) throw new Error('prior evidence changed');
  return { preregistrationSha256: digest(prereg), constructionSourceSha256, designReviewSha256: digest(reviewBytes),
    engineSha256: digest(await readFile(fileURLToPath(import.meta.url))), coreSha256: digest(core),
    priorEvidenceSha256: digest(prior),
    reusedV1HelperSha256: digest(await readFile(new URL('../improvement/experiment.mjs', root))) };
}

function next(progress) {
  const done = (candidate, scenario, split) => progress.rows.some(r => r.policyId === candidate.id && r.scenarioId === scenario.id && r.split === split);
  for (const candidate of [BASELINE, ...CANDIDATES]) for (const scenario of P.development)
    if (!done(candidate, scenario, 'development')) return { candidate, scenario, split: 'development' };
  if (!progress.frozen) {
    progress.frozen = selectDevelopment(progress.rows);
    progress.frozenAtEvaluationCount = progress.rows.length;
    progress.frozenBeforeFinal = true;
  }
  for (const candidate of [BASELINE, { ...progress.frozen, id: 'frozen' }]) for (const scenario of P.final)
    if (!done(candidate, scenario, 'final')) return { candidate, scenario, split: 'final' };
  return null;
}

async function publish(directory, progress) {
  const { lastWorld, ...report } = progress;
  await save(directory, 'results.json', { ...report, preregistration: '../PREREGISTRATION.json',
    scope: 'Offline threshold selection; no frontier RSI, network, models, source rewrite or production promotion.',
    observedCompletedTicks: progress.ledger.reservations.reduce((n, r) => n + (r.observedTicks ?? 0), 0),
    interruptedTicksUpperBound: progress.ledger.reservations.filter(r => r.observedTicks === null).reduce((n, r) => n + r.reservedTicks, 0),
    finalWorldScope: 'Last candidate evaluation retained as evidence, not an automatically adopted live world.' });
  await save(directory, 'final_world.json', lastWorld);
}

export async function run(directory, { stopAfter = B.expectedEvaluations } = {}) {
  if (!Number.isInteger(stopAfter) || stopAfter < 1 || stopAfter > B.expectedEvaluations) throw new Error('invalid stop-after');
  const identity = await identityAndApproval(); // Required before any reset, world step or output directory creation.
  await mkdir(directory, { recursive: true });
  const lock = await open(path.join(directory, '.lock'), 'wx'), start = performance.now(), cpu = process.cpuUsage();
  try {
    let progress;
    try {
      progress = decode(JSON.parse(await readFile(path.join(directory, 'checkpoint.json'), 'utf8')));
      if (JSON.stringify(progress.identity) !== JSON.stringify(identity)) throw new Error('resume identity changed');
      if (progress.ledger.limit !== B.maximumExperimentTicks || progress.ledger.reservedTicks > B.maximumExperimentTicks ||
          progress.ledger.reservedTicks !== progress.ledger.reservations.reduce((sum, r) => sum + r.reservedTicks, 0)) throw new Error('resume ledger mismatch');
      if (progress.pending !== null) { progress.ledger.reservations[progress.pending].state = 'interrupted_unknown_actual'; progress.pending = null; }
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      progress = { schema: 'merlin-parameter-progress/2', identity, rows: [], frozen: null, pending: null, complete: false,
        ledger: { limit: B.maximumExperimentTicks, reservedTicks: 0, reservations: [] }, invocations: [] };
    }
    if (progress.complete) { await publish(directory, progress); return progress; }
    let count = 0, job;
    while (count < stopAfter && (job = next(progress))) {
      const planned = B.horizonTicks + B.replayTicksPerEvaluation;
      const entry = reserve(progress.ledger, `${job.split}/${job.candidate.id}/${job.scenario.id}`, planned);
      progress.pending = progress.ledger.reservations.length - 1;
      await save(directory, 'checkpoint.json', encode(progress)); // Includes frozen policy before any final tick.
      const meter = { used: 0, limit: planned };
      const result = await evaluate(job.candidate, job.scenario, job.split, meter, {
        midpoint: async fixture => { if (!progress.rows.length) await save(directory, 'resume_fixture.json', fixture); },
      });
      entry.observedTicks = meter.used; entry.state = 'completed'; progress.pending = null;
      progress.rows.push(result.row); progress.lastWorld = result.world;
      await save(directory, 'checkpoint.json', encode(progress)); count++;
    }
    if (progress.rows.length === B.expectedEvaluations) {
      progress.verdict = finalGate(progress.frozen, progress.rows.filter(r => r.split === 'final')); progress.complete = true;
    }
    const cpuUsed = process.cpuUsage(cpu);
    progress.invocations.push({ wallSeconds: (performance.now() - start) / 1000, userCpuSeconds: cpuUsed.user / 1e6,
      systemCpuSeconds: cpuUsed.system / 1e6, processPeakRssBytes: process.resourceUsage().maxRSS * 1024,
      externalApiCalls: 0, measuredLocalEnergyJ: null, measuredTotalCostUsd: null });
    await save(directory, 'checkpoint.json', encode(progress));
    if (progress.complete) await publish(directory, progress);
    return progress;
  } finally { await lock.close(); await unlink(path.join(directory, '.lock')); }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const output = path.resolve(process.argv[2] ?? fileURLToPath(new URL('run/', import.meta.url)));
  const result = await run(output, { stopAfter: process.argv[3] ? Number(process.argv[3]) : B.expectedEvaluations });
  console.log(JSON.stringify({ complete: result.complete, evaluations: result.rows.length,
    reservedTicks: result.ledger.reservedTicks, verdict: result.verdict ?? null }, null, 2));
}
