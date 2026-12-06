/** Scenario construction only. This file never imports or steps the world core. */
import { createHash } from 'node:crypto';
import { readFile, open, chmod } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const digest = data => createHash('sha256').update(data).digest('hex');
function draw(seed, caseIndex, field) {
  const bytes = createHash('sha256').update(`merlin-improvement-v2:${seed}:${caseIndex}:${field}`).digest();
  return bytes.readUInt32BE(0) / 4294967296;
}
const rounded = (value, digits) => Number(value.toFixed(digits));
export function constructScenarios(seed, split) {
  return Array.from({ length: 3 }, (_, i) => ({
    id: `${split}_${i + 1}`, seed, caseIndex: i,
    initial: {
      sun: rounded(.20 + .75 * draw(seed, i, 'sun'), 2),
      ambientC: rounded(26 + 9 * draw(seed, i, 'ambient'), 1),
      avatarEnergyFraction: rounded(.08 + .45 * draw(seed, i, 'avatar'), 2),
      stationEnergyFraction: rounded(.02 + .23 * draw(seed, i, 'station'), 2),
    },
    sunlightInterruption: {
      startTick: Math.floor(1500 + 1501 * draw(seed, i, 'start')),
      durationTicks: Math.floor(600 + 601 * draw(seed, i, 'duration')),
      sun: 0,
    },
  }));
}
export const BASELINE = Object.freeze({ id: 'baseline', parameters: null });
export const CANDIDATES = Object.freeze([
  { id: 'prior_shade', parameters: { chargeOn: .35, chargeOff: .70, shadeOn: 37.9 } },
  { id: 'energy_buffer', parameters: { chargeOn: .45, chargeOff: .75, shadeOn: 37.9 } },
  { id: 'short_charge', parameters: { chargeOn: .35, chargeOff: .55, shadeOn: 38.1 } },
]);

export const PROTOCOL = Object.freeze({
  schema: 'merlin-bounded-parameter-preregistration/2', source: 'simulation', contentClass: 'synthetic',
  priorEvidence: {
    results: '../improvement/run/results.json',
    sha256: 'cd43e923c4d935ed7864facbcd35e151237ab5b3e46821c10efa871e4201c464',
    lessons: ['Generation 2 tied the earlier-shade winner; no further improvement was demonstrated.',
      'The fixed 5-second final gate exceeded the old final set\'s available headroom; baseline was retained.'],
    reuse: 'Use the prior shade controller as one declared candidate, not as fresh evidence. No v1 scenarios or final outcomes are used to select v2 parameters.',
  },
  coreSha256: 'c1c84f562bead6d60cc8886732cb8028e5845dc3252b5c0bdbd9a28ca8a83927',
  construction: {
    algorithm: 'SHA256 of merlin-improvement-v2:seed:caseIndex:field; first uint32 big-endian divided by 2^32; exact transformations in preregister.mjs.',
    developmentSeed: 2026120601, finalSeed: 2026120602,
    ranges: { sun: [.20, .95], ambientC: [26, 35], avatarEnergyFraction: [.08, .53],
      stationEnergyFraction: [.02, .25], interruptionStartTick: [1500, 3000], interruptionDurationTicks: [600, 1200] },
    interruption: 'Set input.sun=0 for startTick <= current tick < startTick+durationTicks; restore initial sun afterward. Buffers may continue supplying loads. This is not complete electrical power loss.',
    baselineCalibrationRuns: 0,
  },
  development: constructScenarios(2026120601, 'dev'),
  final: constructScenarios(2026120602, 'final'),
  candidates: CANDIDATES,
  baseline: 'Unchanged core built-in homeostasis, with its default obstacles and one power_module project requested at tick 0.',
  candidateController: {
    source: 'User-authorized deterministic script through applyManualAction; no LLM/model output.',
    rulesInPriorityOrder: ['Charge if energy fraction <=.10, or keep charging while previous mode=charge and fraction<.20.',
      'Seek shade if temperature>=shadeOn, or keep shade while previous mode=shade and temperature>shadeOn-.8.',
      'Charge if energy fraction<chargeOn, or keep charging while previous mode=charge and fraction<chargeOff.',
      'Rest if fatigue>=.55, or keep resting while previous mode=rest and fatigue>.10; otherwise idle.'],
    command: 'Apply on mode change or before 30-second override expiry; no direct world-state or energy edits.',
  },
  objective: {
    name: 'ready_seconds', direction: 'higher', readyTick: 'energy>=.20*capacity AND temperature<=38.4 C AND fatigue<=.55',
    absoluteMeanGainSeconds: 1, baselineUnreadyFractionRecovered: .10,
    arithmetic: 'D = 600 - mean(baseline ready seconds); G = mean(candidate ready seconds) - mean(baseline ready seconds). Require G>=max(1,.10*D).',
    notAssessable: 'Missing/nonfinite baseline, failed baseline invariants/task/checkpoint, or D<1 second. Zero headroom never passes; no division by zero.',
    feasibility: 'For D>=1, max(1,.10*D)<=D, so the required gain never exceeds the theoretical readiness headroom. This does not guarantee any candidate can attain it.',
  },
  gates: {
    exactPairs: 'Exactly one baseline and frozen-candidate result for each of the three preregistered final IDs; no extras or duplicates.',
    perCase: ['No decrease in ready seconds.', 'No increase in depleted ticks (energy<=1 J), hot ticks (>40 C), or high-fatigue ticks (>0.8).',
      'Power-module project completes within horizon and no later than paired baseline.', 'Operational energy conserved; core validation passes; midpoint continuation and final checkpoint round trip are exact.'],
    outcome: 'retain_offline_candidate, reject_keep_baseline, or not_assessable_keep_baseline; never production promotion.',
  },
  sequence: ['Before any simulation, persist this preregistration and obtain independent design approval.',
    'Evaluate baseline and three candidates on all three development scenarios:12 evaluations.',
    'Choose the feasible candidate with greatest development mean readiness, strictly above baseline; ties follow declared order. Otherwise freeze baseline.',
    'Persist the frozen policy before any final scenario is stepped.',
    'Evaluate final baseline and frozen policy once each on three final scenarios:6 evaluations.',
    'Apply the fixed final gate once. Preserve result; no retuning, extra search or production changes.'],
  budget: { dtSeconds: .1, horizonTicks: 6000, replayTicksPerEvaluation: 64, expectedEvaluations: 18,
    expectedExperimentTicks: 109152, maximumExperimentTicks: 128000,
    authorTestTickAllowance: 1000, independentReviewTickAllowance: 1000, maximumCombinedCoreTicks: 130000,
    maximumRetainedOutputBytes: 5000000, externalApiCalls: 0, paidRequests: 0,
    measuredLocalEnergyJ: null, measuredTotalCostUsd: null },
  checkpoint: 'Reserve an entire evaluation before stepping; completed cases are resumed without repetition. Crash reservations are never reclaimed. Midpoint world export/import plus controller memory replays64 ticks against uninterrupted execution. Source/plan/core hashes bind resume. Single local writer only.',
  limits: ['One toy simulator; six fixed seeded cases do not establish statistical or physical generalization.',
    'Threshold selection is parameter adaptation, not recursive frontier-model self-improvement.',
    'No core/model-policy/v1 edits, external model, network, dependency, hardware or production promotion.'],
});

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const sourceSha256 = digest(await readFile(fileURLToPath(import.meta.url)));
  const file = new URL('PREREGISTRATION.json', import.meta.url);
  const bytes = JSON.stringify({ ...PROTOCOL, constructionSourceSha256: sourceSha256 }, null, 2) + '\n';
  const handle = await open(file, 'wx');
  try { await handle.writeFile(bytes); await handle.sync(); } finally { await handle.close(); }
  await chmod(file, 0o444); await chmod(fileURLToPath(import.meta.url), 0o444);
  console.log(JSON.stringify({ file: fileURLToPath(file), sha256: digest(bytes), constructionSourceSha256: sourceSha256,
    experimentEvaluationsPerformed: 0, expectedExperimentTicks: PROTOCOL.budget.expectedExperimentTicks }, null, 2));
}
