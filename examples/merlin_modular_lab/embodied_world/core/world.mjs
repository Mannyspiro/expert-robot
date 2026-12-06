/** Deterministic, synthetic embodied world. No provider, physics certification,
 * biological feeling, hardware control, network call or production job queue.
 * Positions are horizontal XZ meters. All power/heat parameters are declared
 * toy-model assumptions, not measurements of a person or real apparatus. */

export const WORLD_SCHEMA = 'merlin-embodied-world/1';
export const EXPORT_SCHEMA = 'merlin-embodied-export/1';
export const MAX_DT_S = 0.1;
export const MAX_EXPORT_BYTES = 512 * 1024;
export const SPEC = Object.freeze({
  sizeM: 48, avatarRadiusM: 0.38, avatarCapacityJ: 12000, stationCapacityJ: 20000,
  walkMps: 2, runMps: 3.6, botMps: 2, botRadiusM: 0.3,
  basePanelAreaM2: 0.45, modulePanelAreaM2: 0.35, irradianceWm2: 1000,
  panelEfficiency: 0.22, controllerEfficiency: 0.9, wirelessEfficiency: 0.72,
  padInputLimitW: 80, baseLoadW: 6, bodyIdleW: 8, bodyWalkExtraW: 12,
  bodyRunExtraW: 24, bodyHeatCapacityJPerC: 1200, bodyCoolingWPerC: 8,
  bodySolarHeatW: 60, metabolicHeatFraction: 0.7, botTravelW: 8,
});
export const BUILD_STAGES = Object.freeze([
  Object.freeze({ name: 'foundation', requiredJ: 64 }),
  Object.freeze({ name: 'frame', requiredJ: 96 }),
  Object.freeze({ name: 'panel', requiredJ: 80 }),
]);
const ACTIONS = new Set(['charge', 'shade', 'rest', 'idle', 'manual']);
const ROLES = ['surveyor', 'builder', 'verifier'];
const LEDGER_FIELDS = ['initialStoredJ', 'solarIncidentJ', 'panelLossJ', 'controllerLossJ',
  'overflowJ', 'loadDeliveredJ', 'wirelessLossJ', 'bodyConsumedJ'];
const CANDIDATES = Object.freeze([
  Object.freeze({ id: 'canopy_edge', x: 2, z: -2 }),
  Object.freeze({ id: 'east_open', x: 10, z: -6 }),
  Object.freeze({ id: 'west_open', x: -10, z: 7 }),
]);
const encoder = new TextEncoder();
const clone = value => JSON.parse(JSON.stringify(value));
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
const distance = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const position = (x, z) => ({ x, z });

function finite(value, name, low = -1e12, high = 1e12) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < low || value > high)
    throw new RangeError(`${name} must be finite in [${low}, ${high}]`);
  return value;
}
function identifier(value, name) {
  if (typeof value !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(value))
    throw new TypeError(`${name} must be a bounded safe identifier`);
  return value;
}
function object(value, name) {
  if (!value || typeof value !== 'object' || Array.isArray(value) || Object.getPrototypeOf(value) !== Object.prototype)
    throw new TypeError(`${name} must be a plain object`);
  return value;
}
function keys(value, allowed, name) {
  object(value, name);
  if (Object.keys(value).some(key => !allowed.includes(key))) throw new TypeError(`${name} has an unsupported field`);
}
function bool(value, name) {
  if (typeof value !== 'boolean') throw new TypeError(`${name} must be boolean`);
}
function validPosition(value, name, bound = 24) {
  keys(value, ['x', 'z'], name);
  finite(value.x, name + '.x', -bound, bound); finite(value.z, name + '.z', -bound, bound);
}
function canonical(value) {
  if (value === null || typeof value === 'boolean' || typeof value === 'string') return JSON.stringify(value);
  if (typeof value === 'number') { finite(value, 'JSON number'); return JSON.stringify(value); }
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  object(value, 'JSON object');
  return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
}
function emit(state, type, data = {}, source = 'simulation') {
  state.eventCounter += 1;
  state.events.push({ id: `${state.sessionId}:event:${state.eventCounter}`, tick: state.tick,
    timeS: state.timeS, source, type, data });
  if (state.events.length > 128) state.events.shift();
}
function defaultObstacles() {
  const result = [{ id: 'center_pedestal', x: 0, z: 0, radiusM: 0.85 },
    { id: 'station_body', x: 8, z: 4, radiusM: 0.65 }];
  for (let i = 0; i < 6; i++) {
    const angle = i * Math.PI / 3;
    result.push({ id: `column_${i}`, x: 4.2 * Math.cos(angle), z: -4.2 * Math.sin(angle), radiusM: 0.16 });
  }
  [0, 120, 180].forEach((degrees, i) => {
    const angle = degrees * Math.PI / 180;
    result.push({ id: `bench_${i}`, x: 3.15 * Math.cos(angle), z: -3.15 * Math.sin(angle), radiusM: 0.48 });
  });
  return result;
}

export function createWorld(options = {}) {
  keys(options, ['sessionId', 'sun', 'ambientC', 'avatarEnergyFraction', 'stationEnergyFraction', 'homeostasis', 'obstacles'], 'options');
  const sessionId = identifier(options.sessionId ?? 'demo-session', 'sessionId');
  const sun = finite(options.sun ?? 0.85, 'sun', 0, 1);
  const ambientC = finite(options.ambientC ?? 32, 'ambientC', -10, 50);
  const avatarEnergy = finite(options.avatarEnergyFraction ?? 0.38, 'avatarEnergyFraction', 0, 1) * SPEC.avatarCapacityJ;
  const stationEnergy = finite(options.stationEnergyFraction ?? 0.3, 'stationEnergyFraction', 0, 1) * SPEC.stationCapacityJ;
  const homeostasis = options.homeostasis ?? true; bool(homeostasis, 'homeostasis');
  const state = {
    schema: WORLD_SCHEMA, source: 'simulation', contentClass: 'synthetic', sessionId,
    tick: 0, timeS: 0, paused: false, environment: { sun, ambientC },
    player: { position: position(0, 9), velocity: position(0, 0), energyJ: avatarEnergy,
      capacityJ: SPEC.avatarCapacityJ, temperatureC: 36.5, fatigue: 0, homeostasis,
      goal: 'idle', goalSource: 'baseline', contacts: [], nav: null },
    station: { position: position(8, 4), energyJ: stationEnergy, capacityJ: SPEC.stationCapacityJ },
    pad: { position: position(6, 4), radiusM: 1.25 },
    shade: { position: position(2, -1), radiusM: 5.8 },
    solar: { baseAreaM2: SPEC.basePanelAreaM2, totalAreaM2: SPEC.basePanelAreaM2 },
    bots: ROLES.map((role, i) => ({ id: role, role, position: position(-8 - i * 1.4, 9 + i),
      velocity: position(0, 0), mode: 'idle', target: null, workJ: 0, contacts: [], nav: null })),
    project: null, projectReceipts: [], constructions: [], artifacts: [],
    events: [], eventCounter: 0,
    energyLedger: { initialStoredJ: avatarEnergy + stationEnergy, solarIncidentJ: 0,
      panelLossJ: 0, controllerLossJ: 0, overflowJ: 0, loadDeliveredJ: 0,
      wirelessLossJ: 0, bodyConsumedJ: 0 },
    lastFlow: { solarIncidentW: 0, solarToStationW: 0, loadDemandW: 0, loadDeliveredW: 0,
      wirelessInputW: 0, wirelessDeliveredW: 0, bodyConsumedW: 0, overflowW: 0 },
    obstacles: options.obstacles === undefined ? defaultObstacles() : clone(options.obstacles),
    externalSensorSamples: [], actionOverride: null,
  };
  emit(state, 'world_created', { initialAvatarEnergyJ: avatarEnergy, initialStationEnergyJ: stationEnergy,
    energyBasis: 'explicitly precharged reset scenario' });
  validateWorld(state);
  return state;
}

function exposureAt(state, point) {
  // The actual pavilion canopy is centered at the origin. The shade target is
  // an accessible point beneath it, not the center of its circular footprint.
  return Math.hypot(point.x, point.z) <= state.shade.radiusM ? 0.18 : 1;
}
function collisionIds(state, point, radius, ignoreConstruction = null) {
  const ids = [];
  if (Math.abs(point.x) + radius > 24 || Math.abs(point.z) + radius > 24) ids.push('world_boundary');
  for (const item of state.obstacles)
    if (Math.hypot(point.x - item.x, point.z - item.z) < radius + item.radiusM) ids.push(item.id);
  for (const item of state.constructions)
    if (item.id !== ignoreConstruction && item.stages.foundation && distance(point, item.position) < radius + 1.1) ids.push(item.id);
  return ids;
}
function moveActor(state, actor, direction, speed, dt, radius) {
  const start = { ...actor.position };
  const next = position(clamp(start.x + direction.x * speed * dt, -24 + radius, 24 - radius),
    clamp(start.z + direction.z * speed * dt, -24 + radius, 24 - radius));
  actor.contacts = collisionIds(state, next, radius).slice(0, 8);
  if (!actor.contacts.length) actor.position = next;
  else {
    const xOnly = position(next.x, start.z);
    if (!collisionIds(state, xOnly, radius).length) actor.position.x = xOnly.x;
    const zOnly = position(actor.position.x, next.z);
    if (!collisionIds(state, zOnly, radius).length) actor.position.z = zOnly.z;
  }
  if (Math.abs(start.x + direction.x * speed * dt) > 24 - radius || Math.abs(start.z + direction.z * speed * dt) > 24 - radius)
    actor.contacts = [...new Set([...actor.contacts, 'world_boundary'])].slice(0, 8);
  actor.velocity = position((actor.position.x - start.x) / dt, (actor.position.z - start.z) / dt);
}
function planPath(state, start, target, radius) {
  const cell = point => position(clamp(Math.round(point.x), -23, 23), clamp(Math.round(point.z), -23, 23));
  const key = point => `${point.x},${point.z}`;
  const first = cell(start), last = cell(target);
  const queue = [first], previous = new Map([[key(first), null]]);
  for (let i = 0; i < queue.length && queue.length <= 2209; i++) {
    const current = queue[i];
    if (key(current) === key(last)) {
      const path = []; let cursor = current;
      while (previous.get(key(cursor)) !== null) { path.push(cursor); cursor = previous.get(key(cursor)); }
      path.reverse(); path.push({ ...target });
      return path;
    }
    for (const [dx, dz] of [[1, 0], [0, 1], [-1, 0], [0, -1]]) {
      const next = position(current.x + dx, current.z + dz), id = key(next);
      if (Math.abs(next.x) > 23 || Math.abs(next.z) > 23 || previous.has(id) || collisionIds(state, next, radius).length) continue;
      previous.set(id, current); queue.push(next);
    }
  }
  return null;
}
function directionTo(state, actor, target, radius) {
  if (distance(actor.position, target) <= 0.18) return position(0, 0);
  const signature = `${target.x},${target.z}`;
  if (!actor.nav || actor.nav.signature !== signature) {
    const path = planPath(state, actor.position, target, radius);
    actor.nav = { signature, path: path ?? [], cursor: 0, blocked: path === null };
  }
  if (actor.nav.blocked) return position(0, 0);
  while (actor.nav.cursor < actor.nav.path.length - 1 && distance(actor.position, actor.nav.path[actor.nav.cursor]) < 0.12) actor.nav.cursor++;
  const point = actor.nav.path[actor.nav.cursor] ?? target;
  const length = distance(actor.position, point);
  return length > 1e-9 ? position((point.x - actor.position.x) / length, (point.z - actor.position.z) / length) : position(0, 0);
}
function playerDirection(state, input) {
  const player = state.player, move = input.move ?? position(0, 0);
  const length = Math.hypot(move.x, move.z);
  if (length > 1e-9) {
    player.goal = 'manual'; player.goalSource = 'user'; player.nav = null;
    return position(move.x / Math.max(1, length), move.z / Math.max(1, length));
  }
  if (state.actionOverride && state.actionOverride.untilTimeS <= state.timeS) state.actionOverride = null;
  let goal = 'idle';
  if (state.actionOverride) { goal = state.actionOverride.action; player.goalSource = state.actionOverride.source; }
  else {
    player.goalSource = 'baseline';
    if (player.homeostasis) {
      if (player.temperatureC >= 38.4 || (player.goal === 'shade' && player.temperatureC > 37.2)) goal = 'shade';
      else if (player.energyJ < 0.25 * player.capacityJ || (player.goal === 'charge' && player.energyJ < 0.8 * player.capacityJ)) goal = 'charge';
      else if (player.fatigue >= 0.55 || (player.goal === 'rest' && player.fatigue > 0.1)) goal = 'rest';
    }
  }
  player.goal = goal;
  const target = goal === 'charge' ? state.pad.position : goal === 'shade' ? state.shade.position : null;
  return target ? directionTo(state, player, target, SPEC.avatarRadiusM) : position(0, 0);
}

function evaluateCandidate(state, candidate) {
  const point = position(candidate.x, candidate.z);
  const clearance = collisionIds(state, point, 1.3).length === 0;
  const lightFraction = exposureAt(state, point), cableDistanceM = distance(point, state.station.position);
  const potentialW = SPEC.modulePanelAreaM2 * SPEC.irradianceWm2 * SPEC.panelEfficiency * SPEC.controllerEfficiency * lightFraction;
  return { id: candidate.id, position: point, valid: clearance, lightFraction, cableDistanceM, potentialW,
    scoreW: potentialW - 0.35 * cableDistanceM,
    metric: 'reference sun=1 electrical estimate minus 0.35 W per cable meter; clearance required', source: 'simulation' };
}
function failProject(state, reason) {
  const job = state.project;
  job.status = 'failed'; job.phase = 'failed'; job.failure = reason;
  state.projectReceipts.push({ id: job.id, requestId: job.requestId, kind: job.kind, status: 'failed', artifactId: null });
  emit(state, 'project_failed', { projectId: job.id, reason });
}
export function requestProject(state, request) {
  validateWorld(state, false);
  keys(request, ['requestId', 'kind'], 'project request');
  identifier(request.requestId, 'requestId');
  if (request.kind !== 'power_module') throw new TypeError('only the bounded power_module project is supported');
  if (state.project?.requestId === request.requestId) return state.project;
  const prior = state.projectReceipts.find(item => item.requestId === request.requestId);
  if (prior) return prior;
  if (state.project?.status === 'running') throw new Error('one simulation project can run at a time');
  if (state.projectReceipts.length >= 8) throw new RangeError('session project limit reached');
  state.project = { id: `${state.sessionId}:project:${request.requestId}`, requestId: request.requestId,
    kind: request.kind, status: 'running', phase: 'survey', createdTick: state.tick,
    survey: { index: 0, results: [], workJ: 0 }, selected: null,
    build: { stageIndex: 0, workJ: 0 }, verify: { workJ: 0 }, constructionId: null, artifactId: null };
  for (const bot of state.bots) { bot.nav = null; bot.workJ = 0; }
  emit(state, 'project_requested', { projectId: state.project.id, requestId: request.requestId });
  return state.project;
}
function botIntent(state, bot, dt) {
  const job = state.project;
  if (!job || job.status !== 'running') { bot.mode = 'idle'; bot.target = null; return { requestJ: 0 }; }
  let target, powerW, remainingJ;
  if (job.phase === 'survey' && bot.role === 'surveyor') {
    const candidate = CANDIDATES[job.survey.index]; target = position(candidate.x, candidate.z);
    powerW = 6; remainingJ = 12 - job.survey.workJ;
  } else if (job.phase === 'build' && bot.role === 'builder') {
    target = position(job.selected.position.x + 1.7, job.selected.position.z);
    powerW = 16; remainingJ = BUILD_STAGES[job.build.stageIndex].requiredJ - job.build.workJ;
  } else if (job.phase === 'verify' && bot.role === 'verifier') {
    target = position(job.selected.position.x, job.selected.position.z + 1.7);
    powerW = 6; remainingJ = 18 - job.verify.workJ;
  } else { bot.mode = 'idle'; bot.target = null; return { requestJ: 0 }; }
  bot.target = target;
  if (distance(bot.position, target) > 0.22) {
    bot.mode = 'travelling';
    const direction = directionTo(state, bot, target, SPEC.botRadiusM);
    if (bot.nav?.blocked) { bot.mode = 'blocked'; failProject(state, 'navigation_blocked'); return { requestJ: 0 }; }
    return { requestJ: SPEC.botTravelW * dt, direction, travelling: true };
  }
  bot.mode = job.phase === 'survey' ? 'surveying' : job.phase === 'build' ? 'building' : 'verifying';
  return { requestJ: Math.min(powerW * dt, Math.max(0, remainingJ)), travelling: false, phase: job.phase };
}
function completeProject(state) {
  const job = state.project, construction = state.constructions.find(item => item.id === job.constructionId);
  const balance = energyBalance(state);
  const checks = [
    { name: 'three_construction_stages', passed: BUILD_STAGES.every(stage => construction.stages[stage.name]) },
    { name: 'placement_clearance', passed: collisionIds(state, construction.position, 1.3, construction.id).length === 0 },
    { name: 'operational_energy_balance', passed: balance.conserved, residualJ: balance.residualJ },
    { name: 'unique_project_output', passed: !state.artifacts.some(item => item.content.projectId === job.id) },
  ];
  if (!checks.every(check => check.passed)) { failProject(state, 'simulation_verification_failed'); return; }
  construction.active = true;
  state.solar.totalAreaM2 = SPEC.basePanelAreaM2 + state.constructions.filter(item => item.active).length * SPEC.modulePanelAreaM2;
  const artifactId = `${job.id}:artifact`;
  state.artifacts.push({ id: artifactId, schema: 'merlin-sim-project-artifact/1', source: 'simulation', contentClass: 'synthetic',
    name: `${job.requestId}.json`, mediaType: 'application/json',
    content: { projectId: job.id, requestId: job.requestId, selectedCandidate: clone(job.selected),
      surveyResults: clone(job.survey.results), construction: clone(construction), checks,
      energySnapshot: clone(balance), completedTick: state.tick,
      scope: 'simulation-only; no hardware validation, biological claim, or LLM research' } });
  job.status = 'completed'; job.phase = 'complete'; job.artifactId = artifactId; job.completedTick = state.tick;
  for (const bot of state.bots) { bot.mode = 'idle'; bot.target = null; bot.velocity = position(0, 0); }
  state.projectReceipts.push({ id: job.id, requestId: job.requestId, kind: job.kind, status: 'completed', artifactId });
  emit(state, 'project_verified', { projectId: job.id, artifactId });
}
function advanceBot(state, bot, intent, deliveredJ, dt) {
  bot.velocity = position(0, 0);
  if (!intent.requestJ) return;
  if (deliveredJ <= 0) { bot.mode = 'waiting_power'; return; }
  if (intent.travelling) {
    moveActor(state, bot, intent.direction, SPEC.botMps * deliveredJ / intent.requestJ, dt, SPEC.botRadiusM);
    return;
  }
  const job = state.project;
  if (!job || job.status !== 'running' || job.phase !== intent.phase) return;
  bot.workJ += deliveredJ;
  if (job.phase === 'survey') {
    job.survey.workJ += deliveredJ;
    if (job.survey.workJ + 1e-9 < 12) return;
    const result = evaluateCandidate(state, CANDIDATES[job.survey.index]);
    job.survey.results.push(result); job.survey.index++; job.survey.workJ = 0; bot.workJ = 0;
    emit(state, 'candidate_surveyed', { projectId: job.id, candidateId: result.id, scoreW: result.scoreW, valid: result.valid });
    if (job.survey.index === CANDIDATES.length) {
      job.selected = [...job.survey.results].filter(item => item.valid).sort((a, b) => b.scoreW - a.scoreW || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))[0] ?? null;
      if (!job.selected) { failProject(state, 'no_clear_candidate'); return; }
      job.phase = 'build'; job.constructionId = `${job.id}:module`;
      state.constructions.push({ id: job.constructionId, projectId: job.id, position: clone(job.selected.position),
        stages: { foundation: false, frame: false, panel: false }, active: false, panelAreaM2: SPEC.modulePanelAreaM2 });
      emit(state, 'site_selected', { projectId: job.id, candidateId: job.selected.id });
    }
  } else if (job.phase === 'build') {
    job.build.workJ += deliveredJ;
    const stage = BUILD_STAGES[job.build.stageIndex];
    if (job.build.workJ + 1e-9 < stage.requiredJ) return;
    state.constructions.find(item => item.id === job.constructionId).stages[stage.name] = true;
    job.build.stageIndex++; job.build.workJ = 0; bot.workJ = 0;
    emit(state, 'component_built', { projectId: job.id, component: stage.name });
    if (job.build.stageIndex === BUILD_STAGES.length) job.phase = 'verify';
  } else {
    job.verify.workJ += deliveredJ;
    if (job.verify.workJ + 1e-9 >= 18) completeProject(state);
  }
}

export function energyBalance(state) {
  const ledger = state.energyLedger;
  const availableJ = ledger.initialStoredJ + ledger.solarIncidentJ;
  const storedJ = state.station.energyJ + state.player.energyJ;
  const spentJ = LEDGER_FIELDS.slice(2).reduce((sum, key) => sum + ledger[key], 0);
  const residualJ = availableJ - storedJ - spentJ;
  return { scope: 'operational energy; thermal exchange is a separate toy model', availableJ, storedJ, spentJ, residualJ,
    conserved: Math.abs(residualJ) <= 1e-6 + availableJ * 1e-10 };
}

export function stepWorld(state, input = {}, dt) {
  validateWorld(state, false);
  finite(dt, 'dt', Number.MIN_VALUE, MAX_DT_S);
  keys(input, ['move', 'run', 'sun', 'ambientC', 'paused', 'homeostasis'], 'step input');
  if (input.move !== undefined) validPosition(input.move, 'move', 1);
  for (const flag of ['run', 'paused', 'homeostasis']) if (input[flag] !== undefined) bool(input[flag], flag);
  if (input.sun !== undefined) finite(input.sun, 'sun', 0, 1);
  if (input.ambientC !== undefined) finite(input.ambientC, 'ambientC', -10, 50);
  if (input.sun !== undefined) state.environment.sun = input.sun;
  if (input.ambientC !== undefined) state.environment.ambientC = input.ambientC;
  if (input.homeostasis !== undefined) state.player.homeostasis = input.homeostasis;
  if (input.paused !== undefined) state.paused = input.paused;
  if (state.paused) return state;
  if (state.timeS + dt > 86400) throw new RangeError('bounded session duration exceeded');
  state.tick++; state.timeS += dt;
  const direction = playerDirection(state, input);
  const intents = state.bots.map(bot => botIntent(state, bot, dt));
  const ledger = state.energyLedger;
  const exposureArea = SPEC.basePanelAreaM2 + state.constructions.filter(item => item.active)
    .reduce((sum, item) => sum + item.panelAreaM2 * exposureAt(state, item.position), 0);
  const incidentJ = state.environment.sun * SPEC.irradianceWm2 * exposureArea * dt;
  const panelJ = incidentJ * SPEC.panelEfficiency, controllerJ = panelJ * SPEC.controllerEfficiency;
  const acceptedJ = Math.min(controllerJ, state.station.capacityJ - state.station.energyJ);
  state.station.energyJ += acceptedJ;
  ledger.solarIncidentJ += incidentJ; ledger.panelLossJ += incidentJ - panelJ;
  ledger.controllerLossJ += panelJ - controllerJ; ledger.overflowJ += controllerJ - acceptedJ;
  const allocate = wanted => { const granted = Math.min(wanted, state.station.energyJ); state.station.energyJ -= granted; return granted; };
  let loadDeliveredJ = allocate(SPEC.baseLoadW * dt);
  const grants = intents.map(intent => { const value = allocate(intent.requestJ); loadDeliveredJ += value; return value; });
  ledger.loadDeliveredJ += loadDeliveredJ;
  const padActive = distance(state.player.position, state.pad.position) <= state.pad.radiusM;
  const wirelessInputJ = padActive ? allocate(Math.min(SPEC.padInputLimitW * dt,
    (state.player.capacityJ - state.player.energyJ) / SPEC.wirelessEfficiency)) : 0;
  const wirelessDeliveredJ = wirelessInputJ * SPEC.wirelessEfficiency;
  state.player.energyJ += wirelessDeliveredJ; ledger.wirelessLossJ += wirelessInputJ - wirelessDeliveredJ;
  const moving = Math.hypot(direction.x, direction.z) > 1e-9;
  const bodyDemandJ = (SPEC.bodyIdleW + (moving ? (input.run ? SPEC.bodyRunExtraW : SPEC.bodyWalkExtraW) : 0)) * dt;
  const bodyConsumedJ = Math.min(bodyDemandJ, state.player.energyJ);
  state.player.energyJ -= bodyConsumedJ; ledger.bodyConsumedJ += bodyConsumedJ;
  const motionFraction = bodyDemandJ > 0 ? bodyConsumedJ / bodyDemandJ : 0;
  moveActor(state, state.player, direction, (input.run ? SPEC.runMps : SPEC.walkMps) * motionFraction, dt, SPEC.avatarRadiusM);
  const actualSpeed = Math.hypot(state.player.velocity.x, state.player.velocity.z);
  state.player.fatigue = clamp(state.player.fatigue + (actualSpeed > 0.05 ? 0.008 : -0.006) * dt, 0, 1);
  const solarHeatJ = SPEC.bodySolarHeatW * state.environment.sun * exposureAt(state, state.player.position) * dt;
  const coolingJ = SPEC.bodyCoolingWPerC * (state.player.temperatureC - state.environment.ambientC) * dt;
  state.player.temperatureC += (bodyConsumedJ * SPEC.metabolicHeatFraction + solarHeatJ - coolingJ) / SPEC.bodyHeatCapacityJPerC;
  state.lastFlow = { solarIncidentW: incidentJ / dt, solarToStationW: acceptedJ / dt,
    loadDemandW: SPEC.baseLoadW + intents.reduce((sum, item) => sum + item.requestJ / dt, 0),
    loadDeliveredW: loadDeliveredJ / dt, wirelessInputW: wirelessInputJ / dt,
    wirelessDeliveredW: wirelessDeliveredJ / dt, bodyConsumedW: bodyConsumedJ / dt,
    overflowW: (controllerJ - acceptedJ) / dt };
  state.bots.forEach((bot, i) => advanceBot(state, bot, intents[i], grants[i], dt));
  if (!energyBalance(state).conserved) throw new Error('operational energy ledger invariant failed');
  return state;
}

function applyAction(state, proposal, source) {
  validateWorld(state, false);
  keys(proposal, ['action', 'durationSeconds'], 'model proposal');
  if (!ACTIONS.has(proposal.action)) throw new TypeError('unsupported bounded model action');
  const durationSeconds = finite(proposal.durationSeconds ?? 10, 'durationSeconds', 1, 30);
  const receipt = { action: proposal.action, untilTimeS: state.timeS + durationSeconds,
    appliedTick: state.tick, source };
  state.actionOverride = proposal.action === 'manual' ? null : receipt;
  state.player.nav = null; state.player.goal = proposal.action; state.player.goalSource = source;
  emit(state, source === 'user' ? 'manual_action_accepted' : 'model_action_accepted',
    { action: proposal.action, durationSeconds }, source);
  return clone(receipt);
}
export const applyModelAction = (state, proposal) => applyAction(state, proposal, 'model_proposal');
export const applyManualAction = (state, proposal) => applyAction(state, proposal, 'user');

function validateSensorSample(sample) {
  keys(sample, ['schema', 'source', 'deviceId', 'kind', 'value', 'unit', 'sequence'], 'sensor sample');
  if (sample.schema !== 'merlin-sensor-sample/1') throw new TypeError('unsupported sensor schema');
  if (!['simulation', 'hardware_unverified'].includes(sample.source)) throw new TypeError('sensor source must be explicit; no qualified hardware route exists');
  identifier(sample.deviceId, 'deviceId');
  if (!Number.isInteger(sample.sequence) || sample.sequence < 0 || sample.sequence > 1e9) throw new RangeError('invalid sensor sequence');
  const definitions = { ambient_temperature: ['C', -40, 80], light: ['W/m2', 0, 1500], contact: ['boolean'], velocity: ['m/s'] };
  const definition = definitions[sample.kind];
  if (!definition || sample.unit !== definition[0]) throw new TypeError('unsupported sensor kind or unit');
  if (sample.kind === 'contact') bool(sample.value, 'contact');
  else if (sample.kind === 'velocity') validPosition(sample.value, 'velocity', 15);
  else finite(sample.value, sample.kind, definition[1], definition[2]);
}
export function ingestSensorSample(state, sample) {
  validateWorld(state, false);
  validateSensorSample(sample);
  const previous = state.externalSensorSamples.find(item => item.deviceId === sample.deviceId && item.kind === sample.kind);
  if (previous && sample.sequence <= previous.sequence) throw new RangeError('stale sensor sequence');
  const record = { ...clone(sample), receivedTick: state.tick, trust: 'caller_labeled_unverified', effect: 'observation_only_no_control_or_energy_change' };
  if (previous) state.externalSensorSamples.splice(state.externalSensorSamples.indexOf(previous), 1);
  state.externalSensorSamples.push(record);
  if (state.externalSensorSamples.length > 16) state.externalSensorSamples.shift();
  return clone(record);
}

export function observe(state) {
  validateWorld(state, false);
  const sensor = (value, unit) => ({ source: 'simulation', value, unit, tick: state.tick });
  const observation = { schema: 'merlin-embodied-observation/1', source: 'simulation', contentClass: 'synthetic',
    sessionId: state.sessionId, tick: state.tick, timeS: state.timeS, paused: state.paused,
    positionM: clone(state.player.position), goal: state.player.goal, goalSource: state.player.goalSource,
    sensors: { contact: sensor({ grounded: true, obstacleIds: [...state.player.contacts] }, 'contact_state'),
      light: sensor(state.environment.sun * SPEC.irradianceWm2 * exposureAt(state, state.player.position), 'W/m2'),
      ambientTemperature: sensor(state.environment.ambientC, 'C'), bodyTemperature: sensor(state.player.temperatureC, 'C'),
      velocity: sensor(clone(state.player.velocity), 'm/s'), energy: sensor(state.player.energyJ, 'J') },
    fatigue: { source: 'simulation', value: state.player.fatigue, scope: 'toy activity accumulator; not subjective feeling' },
    power: { source: 'simulation', stationEnergyJ: state.station.energyJ, flowsW: clone(state.lastFlow), balance: energyBalance(state) },
    team: state.bots.map(bot => ({ id: bot.id, role: bot.role, positionM: clone(bot.position), mode: bot.mode })),
    project: state.project ? { id: state.project.id, status: state.project.status, phase: state.project.phase,
      surveyedCandidates: state.project.survey.results.length, constructionStages: state.project.build.stageIndex,
      artifactId: state.project.artifactId } : null,
    externalSensors: clone(state.externalSensorSamples),
    limitations: ['simulation only', 'no biological feelings', 'no real hardware validation', 'no automatic LLM research'] };
  if (encoder.encode(canonical(observation)).length > 16384) throw new RangeError('observation bound exceeded');
  return observation;
}

function validateStructure(state) {
  const integer = (value, name, maximum) => {
    if (!Number.isInteger(value) || value < 0 || value > maximum) throw new RangeError(`invalid ${name}`);
  };
  const close = (a, b) => Math.abs(a - b) <= 1e-8;
  const fixedPosition = (actual, expected, name) => {
    validPosition(actual, name);
    if (actual.x !== expected.x || actual.z !== expected.z) throw new RangeError(`${name} is a fixed model anchor`);
  };
  keys(state.environment, ['sun', 'ambientC'], 'environment');
  keys(state.station, ['position', 'energyJ', 'capacityJ'], 'station');
  fixedPosition(state.station.position, position(8, 4), 'station position');
  keys(state.pad, ['position', 'radiusM'], 'pad'); fixedPosition(state.pad.position, position(6, 4), 'pad position');
  if (state.pad.radiusM !== 1.25) throw new RangeError('fixed pad radius changed');
  keys(state.shade, ['position', 'radiusM'], 'shade'); fixedPosition(state.shade.position, position(2, -1), 'shade position');
  if (state.shade.radiusM !== 5.8) throw new RangeError('fixed shade radius changed');
  keys(state.solar, ['baseAreaM2', 'totalAreaM2'], 'solar');
  finite(state.solar.baseAreaM2, 'base solar area', 0, 10);
  finite(state.solar.totalAreaM2, 'total solar area', 0, 10);
  keys(state.energyLedger, LEDGER_FIELDS, 'energy ledger');
  const flowFields = ['solarIncidentW', 'solarToStationW', 'loadDemandW', 'loadDeliveredW',
    'wirelessInputW', 'wirelessDeliveredW', 'bodyConsumedW', 'overflowW'];
  keys(state.lastFlow, flowFields, 'last flow');
  for (const field of flowFields) finite(state.lastFlow[field], field, 0, 10000);
  if (state.lastFlow.wirelessInputW > SPEC.padInputLimitW + 1e-8
      || !close(state.lastFlow.wirelessDeliveredW, state.lastFlow.wirelessInputW * SPEC.wirelessEfficiency)
      || state.lastFlow.loadDeliveredW > state.lastFlow.loadDemandW + 1e-8
      || state.lastFlow.bodyConsumedW > SPEC.bodyIdleW + SPEC.bodyRunExtraW + 1e-8
      || state.lastFlow.solarToStationW + state.lastFlow.overflowW > state.lastFlow.solarIncidentW * SPEC.panelEfficiency * SPEC.controllerEfficiency + 1e-8)
    throw new RangeError('flow violates declared power or efficiency bounds');
  keys(state.player, ['position', 'velocity', 'energyJ', 'capacityJ', 'temperatureC', 'fatigue', 'homeostasis', 'goal', 'goalSource', 'contacts', 'nav'], 'player');
  validPosition(state.player.position, 'player center', 24 - SPEC.avatarRadiusM + 1e-9);
  if (!ACTIONS.has(state.player.goal) || !['baseline', 'user', 'model_proposal'].includes(state.player.goalSource)) throw new TypeError('invalid player intent');
  const modes = ['idle', 'travelling', 'surveying', 'building', 'verifying', 'blocked', 'waiting_power'];
  for (const bot of state.bots) {
    keys(bot, ['id', 'role', 'position', 'velocity', 'mode', 'target', 'workJ', 'contacts', 'nav'], 'bot');
    if (bot.id !== bot.role || !modes.includes(bot.mode)) throw new TypeError('invalid bot identity or mode');
    validPosition(bot.position, 'bot center', 24 - SPEC.botRadiusM + 1e-9);
    if (bot.target !== null) validPosition(bot.target, 'bot target');
  }
  for (const actor of [state.player, ...state.bots]) {
    if (actor.contacts.some(value => typeof value !== 'string' || value.length > 180 || !/^[A-Za-z0-9_.:-]+$/.test(value))) throw new TypeError('invalid contact identity');
    if (actor.nav) {
      keys(actor.nav, ['signature', 'path', 'cursor', 'blocked'], 'navigation'); bool(actor.nav.blocked, 'navigation blocked');
      if (typeof actor.nav.signature !== 'string' || actor.nav.signature.length > 80) throw new TypeError('invalid navigation signature');
    }
  }
  const receipts = new Map();
  for (const receipt of state.projectReceipts) {
    keys(receipt, ['id', 'requestId', 'kind', 'status', 'artifactId'], 'project receipt');
    identifier(receipt.requestId, 'receipt request ID');
    if (receipt.id !== `${state.sessionId}:project:${receipt.requestId}` || receipt.kind !== 'power_module'
        || !['completed', 'failed'].includes(receipt.status)) throw new TypeError('invalid project receipt');
    if (receipt.artifactId !== (receipt.status === 'completed' ? `${receipt.id}:artifact` : null)) throw new TypeError('receipt artifact identity mismatch');
    receipts.set(receipt.id, receipt);
  }
  const constructions = new Map();
  for (const construction of state.constructions) {
    keys(construction, ['id', 'projectId', 'position', 'stages', 'active', 'panelAreaM2'], 'construction');
    keys(construction.stages, ['foundation', 'frame', 'panel'], 'construction stages');
    if (construction.id !== `${construction.projectId}:module` || constructions.has(construction.id)) throw new TypeError('duplicate or invalid construction identity');
    if ((construction.stages.frame && !construction.stages.foundation) || (construction.stages.panel && !construction.stages.frame)) throw new TypeError('construction stages are out of order');
    if (!CANDIDATES.some(candidate => candidate.x === construction.position.x && candidate.z === construction.position.z)) throw new TypeError('construction is outside surveyed candidate positions');
    const receipt = receipts.get(construction.projectId);
    const current = state.project?.id === construction.projectId ? state.project : null;
    if (!receipt && !current) throw new TypeError('orphan construction has no project');
    if (construction.active && receipt?.status !== 'completed') throw new TypeError('active construction lacks a completed receipt');
    if (receipt?.status === 'completed' && !construction.active) throw new TypeError('completed module is not active');
    if (construction.active && collisionIds(state, construction.position, 1.3, construction.id).length) throw new TypeError('active construction placement is inconsistent');
    constructions.set(construction.id, construction);
  }
  const validateCandidate = candidate => {
    keys(candidate, ['id', 'position', 'valid', 'lightFraction', 'cableDistanceM', 'potentialW', 'scoreW', 'metric', 'source'], 'survey candidate');
    const definition = CANDIDATES.find(item => item.id === candidate.id);
    if (!definition || candidate.source !== 'simulation') throw new TypeError('unknown survey candidate');
    fixedPosition(candidate.position, position(definition.x, definition.z), 'candidate position'); bool(candidate.valid, 'candidate valid');
    const expected = evaluateCandidate(state, definition);
    for (const field of ['lightFraction', 'cableDistanceM', 'potentialW', 'scoreW']) {
      finite(candidate[field], field, -1000, 1000);
      if (!close(candidate[field], expected[field])) throw new RangeError('candidate metric is inconsistent');
    }
    if (candidate.metric !== expected.metric) throw new TypeError('candidate metric definition changed');
  };
  const artifacts = new Map();
  for (const artifact of state.artifacts) {
    keys(artifact, ['id', 'schema', 'source', 'contentClass', 'name', 'mediaType', 'content'], 'artifact');
    const content = artifact.content;
    keys(content, ['projectId', 'requestId', 'selectedCandidate', 'surveyResults', 'construction', 'checks', 'energySnapshot', 'completedTick', 'scope'], 'artifact content');
    const receipt = receipts.get(content.projectId), construction = constructions.get(`${content.projectId}:module`);
    if (!receipt || receipt.status !== 'completed' || !construction || !construction.active
        || artifact.id !== receipt.artifactId || content.requestId !== receipt.requestId
        || artifact.name !== `${receipt.requestId}.json`) throw new TypeError('artifact is not linked to its completed project');
    if (canonical(content.construction) !== canonical(construction)) throw new TypeError('artifact construction differs from world construction');
    validateCandidate(content.selectedCandidate);
    if (!content.selectedCandidate.valid || canonical(content.selectedCandidate.position) !== canonical(construction.position)) throw new TypeError('artifact selected position is inconsistent');
    if (!Array.isArray(content.surveyResults) || content.surveyResults.length !== 3) throw new TypeError('artifact must retain three candidate results');
    content.surveyResults.forEach((candidate, i) => {
      validateCandidate(candidate);
      if (candidate.id !== CANDIDATES[i].id) throw new TypeError('survey order changed');
    });
    if (!content.surveyResults.some(candidate => canonical(candidate) === canonical(content.selectedCandidate))) throw new TypeError('selected candidate was not surveyed');
    const expectedChecks = ['three_construction_stages', 'placement_clearance', 'operational_energy_balance', 'unique_project_output'];
    if (!Array.isArray(content.checks) || content.checks.length !== expectedChecks.length
        || content.checks.some((check, i) => check.name !== expectedChecks[i] || check.passed !== true)) throw new TypeError('artifact lacks passing simulation checks');
    const snapshot = content.energySnapshot;
    keys(snapshot, ['scope', 'availableJ', 'storedJ', 'spentJ', 'residualJ', 'conserved'], 'energy snapshot');
    for (const field of ['availableJ', 'storedJ', 'spentJ']) finite(snapshot[field], field, 0, 1e12);
    finite(snapshot.residualJ, 'snapshot residual');
    const residual = snapshot.availableJ - snapshot.storedJ - snapshot.spentJ;
    if (!close(residual, snapshot.residualJ) || Math.abs(residual) > 1e-6 + snapshot.availableJ * 1e-10 || snapshot.conserved !== true)
      throw new TypeError('artifact energy snapshot does not conserve energy');
    integer(content.completedTick, 'artifact tick', state.tick);
    if (content.scope !== 'simulation-only; no hardware validation, biological claim, or LLM research') throw new TypeError('artifact scope changed');
    artifacts.set(artifact.id, artifact);
  }
  for (const receipt of receipts.values()) if (receipt.status === 'completed' && !artifacts.has(receipt.artifactId)) throw new TypeError('completed receipt lacks its output artifact');
  if (state.project) {
    const job = state.project;
    keys(job, ['id', 'requestId', 'kind', 'status', 'phase', 'createdTick', 'survey', 'selected', 'build', 'verify', 'constructionId', 'artifactId', 'completedTick', 'failure'], 'project');
    integer(job.createdTick, 'project creation tick', state.tick);
    keys(job.survey, ['index', 'results', 'workJ'], 'survey'); keys(job.build, ['stageIndex', 'workJ'], 'build'); keys(job.verify, ['workJ'], 'verify');
    job.survey.results.forEach((candidate, i) => { validateCandidate(candidate); if (candidate.id !== CANDIDATES[i].id) throw new TypeError('survey order changed'); });
    if (job.selected) {
      validateCandidate(job.selected);
      if (!job.selected.valid || !job.survey.results.some(candidate => canonical(candidate) === canonical(job.selected))) throw new TypeError('selected site was not a valid surveyed candidate');
    }
    if (job.status === 'running') {
      if (receipts.has(job.id) || !['survey', 'build', 'verify'].includes(job.phase) || job.artifactId !== null) throw new TypeError('running project has terminal state');
      if (job.phase === 'survey' && (job.survey.index >= 3 || job.selected !== null || job.constructionId !== null || job.build.stageIndex !== 0)) throw new TypeError('inconsistent survey phase');
      if (job.phase === 'build' && (job.survey.index !== 3 || job.build.stageIndex >= 3)) throw new TypeError('inconsistent build phase');
      if (job.phase === 'verify' && (job.survey.index !== 3 || job.build.stageIndex !== 3)) throw new TypeError('inconsistent verify phase');
    } else {
      const receipt = receipts.get(job.id);
      if (!receipt || receipt.status !== job.status || receipt.artifactId !== job.artifactId) throw new TypeError('terminal project receipt mismatch');
      if (job.status === 'completed') {
        if (job.phase !== 'complete' || job.build.stageIndex !== 3 || !artifacts.has(job.artifactId)) throw new TypeError('incomplete completed project');
        integer(job.completedTick, 'project completion tick', state.tick);
      } else if (job.phase !== 'failed' || !['navigation_blocked', 'no_clear_candidate', 'simulation_verification_failed'].includes(job.failure)) throw new TypeError('invalid failed project');
    }
    if (['build', 'verify', 'complete'].includes(job.phase)
        && job.constructionId !== `${job.id}:module`) throw new TypeError('project phase requires its construction');
    if (job.constructionId !== null) {
      const construction = constructions.get(job.constructionId);
      if (!construction || construction.projectId !== job.id) throw new TypeError('project construction reference missing');
      const stageCount = BUILD_STAGES.filter(stage => construction.stages[stage.name]).length;
      if (stageCount !== job.build.stageIndex) throw new TypeError('project stage count differs from world construction');
    }
  }
  if (state.actionOverride) {
    keys(state.actionOverride, ['action', 'untilTimeS', 'appliedTick', 'source'], 'action override');
    integer(state.actionOverride.appliedTick, 'action tick', state.tick);
  }
  const sensorKeys = new Set();
  for (const record of state.externalSensorSamples) {
    keys(record, ['schema', 'source', 'deviceId', 'kind', 'value', 'unit', 'sequence', 'receivedTick', 'trust', 'effect'], 'sensor record');
    const sample = {}; for (const key of ['schema', 'source', 'deviceId', 'kind', 'value', 'unit', 'sequence']) sample[key] = record[key];
    validateSensorSample(sample); integer(record.receivedTick, 'sensor tick', state.tick);
    if (record.trust !== 'caller_labeled_unverified' || record.effect !== 'observation_only_no_control_or_energy_change') throw new TypeError('sensor observation cannot assert control authority');
    const key = `${record.deviceId}:${record.kind}`;
    if (sensorKeys.has(key)) throw new TypeError('duplicate external sensor record'); sensorKeys.add(key);
  }
  integer(state.eventCounter, 'event counter', 1000000);
  if (state.eventCounter < state.events.length) throw new TypeError('event sequence is inconsistent');
  const eventTypes = ['world_created', 'project_requested', 'candidate_surveyed', 'site_selected', 'component_built', 'project_verified', 'project_failed', 'manual_action_accepted', 'model_action_accepted'];
  state.events.forEach((event, i) => {
    keys(event, ['id', 'tick', 'timeS', 'source', 'type', 'data'], 'event');
    const index = state.eventCounter - state.events.length + i + 1;
    if (event.id !== `${state.sessionId}:event:${index}` || !eventTypes.includes(event.type)) throw new TypeError('invalid event identity');
    integer(event.tick, 'event tick', state.tick); finite(event.timeS, 'event time', 0, state.timeS);
    const source = event.type === 'manual_action_accepted' ? 'user' : event.type === 'model_action_accepted' ? 'model_proposal' : 'simulation';
    if (event.source !== source) throw new TypeError('event origin label mismatch');
  });
}

export function validateWorld(state, deep = true) {
  object(state, 'world');
  if (state.schema !== WORLD_SCHEMA || state.source !== 'simulation' || state.contentClass !== 'synthetic') throw new TypeError('synthetic world schema required');
  identifier(state.sessionId, 'sessionId');
  if (!Number.isInteger(state.tick) || state.tick < 0 || state.tick > 8640000) throw new RangeError('invalid tick');
  finite(state.timeS, 'timeS', 0, 86400); bool(state.paused, 'paused');
  finite(state.environment.sun, 'sun', 0, 1); finite(state.environment.ambientC, 'ambientC', -10, 50);
  validPosition(state.player.position, 'player position'); validPosition(state.player.velocity, 'player velocity', SPEC.runMps + 1e-6);
  if (state.player.capacityJ !== SPEC.avatarCapacityJ || state.station.capacityJ !== SPEC.stationCapacityJ) throw new RangeError('fixed model capacity changed');
  finite(state.player.energyJ, 'player energy', 0, state.player.capacityJ);
  finite(state.station.energyJ, 'station energy', 0, state.station.capacityJ);
  finite(state.player.temperatureC, 'body temperature', -40, 90); finite(state.player.fatigue, 'fatigue', 0, 1);
  bool(state.player.homeostasis, 'homeostasis');
  for (const key of LEDGER_FIELDS) finite(state.energyLedger[key], key, 0, 1e12);
  if (!energyBalance(state).conserved) throw new RangeError('energy ledger does not conserve declared operational energy');
  if (!Array.isArray(state.bots) || state.bots.length !== 3 || state.bots.some((bot, i) => bot.role !== ROLES[i])) throw new TypeError('three declared bot roles required');
  for (const bot of state.bots) { validPosition(bot.position, 'bot position'); validPosition(bot.velocity, 'bot velocity', SPEC.botMps + 1e-6); finite(bot.workJ, 'bot work', 0, 1000); }
  for (const [name, limit] of [['obstacles', 64], ['constructions', 8], ['projectReceipts', 8], ['artifacts', 8], ['events', 128], ['externalSensorSamples', 16]])
    if (!Array.isArray(state[name]) || state[name].length > limit) throw new RangeError(`${name} exceeds its bound`);
  if (deep) {
    keys(state, ['schema', 'source', 'contentClass', 'sessionId', 'tick', 'timeS', 'paused', 'environment', 'player', 'station', 'pad', 'shade', 'solar',
      'bots', 'project', 'projectReceipts', 'constructions', 'artifacts', 'events', 'eventCounter', 'energyLedger', 'lastFlow', 'obstacles', 'externalSensorSamples', 'actionOverride'], 'world');
    const ids = new Set();
    for (const obstacle of state.obstacles) {
      keys(obstacle, ['id', 'x', 'z', 'radiusM'], 'obstacle'); identifier(obstacle.id, 'obstacle id');
      finite(obstacle.x, 'obstacle x', -24, 24); finite(obstacle.z, 'obstacle z', -24, 24); finite(obstacle.radiusM, 'obstacle radius', 0.05, 3);
      if (ids.has(obstacle.id)) throw new TypeError('duplicate obstacle ID'); ids.add(obstacle.id);
    }
    for (const construction of state.constructions) {
      validPosition(construction.position, 'construction position');
      for (const stage of BUILD_STAGES) bool(construction.stages[stage.name], 'construction stage');
      bool(construction.active, 'construction active');
      if (construction.panelAreaM2 !== SPEC.modulePanelAreaM2 || (construction.active && !BUILD_STAGES.every(stage => construction.stages[stage.name]))) throw new TypeError('invalid active construction');
    }
    if (state.solar.baseAreaM2 !== SPEC.basePanelAreaM2 || Math.abs(state.solar.totalAreaM2 - (SPEC.basePanelAreaM2 + state.constructions.filter(item => item.active).length * SPEC.modulePanelAreaM2)) > 1e-9) throw new RangeError('solar area does not match built modules');
    for (const actor of [state.player, ...state.bots]) {
      if (!Array.isArray(actor.contacts) || actor.contacts.length > 8) throw new TypeError('bounded contact list required');
      if (actor.nav) {
        if (!Array.isArray(actor.nav.path) || actor.nav.path.length > 256 || !Number.isInteger(actor.nav.cursor) || actor.nav.cursor < 0 || actor.nav.cursor > actor.nav.path.length) throw new TypeError('invalid navigation path');
        actor.nav.path.forEach(point => validPosition(point, 'waypoint'));
      }
    }
    if (state.project) {
      identifier(state.project.requestId, 'project request ID');
      if (state.project.id !== `${state.sessionId}:project:${state.project.requestId}` || state.project.kind !== 'power_module') throw new TypeError('invalid project identity');
      if (!['running', 'completed', 'failed'].includes(state.project.status) || !['survey', 'build', 'verify', 'complete', 'failed'].includes(state.project.phase)) throw new TypeError('invalid project state');
      if (!Number.isInteger(state.project.survey.index) || state.project.survey.index < 0 || state.project.survey.index > 3 || !Array.isArray(state.project.survey.results) || state.project.survey.results.length !== state.project.survey.index) throw new TypeError('invalid survey state');
      if (!Number.isInteger(state.project.build.stageIndex) || state.project.build.stageIndex < 0 || state.project.build.stageIndex > 3) throw new TypeError('invalid construction index');
      for (const work of [state.project.survey.workJ, state.project.build.workJ, state.project.verify.workJ]) finite(work, 'project work', 0, 1000);
      if (['build', 'verify', 'complete'].includes(state.project.phase) && !state.project.selected) throw new TypeError('selected site required');
    }
    for (const artifact of state.artifacts)
      if (artifact.schema !== 'merlin-sim-project-artifact/1' || artifact.source !== 'simulation' || artifact.contentClass !== 'synthetic' || artifact.mediaType !== 'application/json') throw new TypeError('synthetic artifact provenance required');
    if (new Set(state.artifacts.map(item => item.id)).size !== state.artifacts.length || new Set(state.projectReceipts.map(item => item.requestId)).size !== state.projectReceipts.length) throw new TypeError('duplicate project output or receipt');
    if (state.actionOverride && (!ACTIONS.has(state.actionOverride.action) || !['model_proposal', 'user'].includes(state.actionOverride.source))) throw new TypeError('invalid action override');
    if (state.actionOverride) finite(state.actionOverride.untilTimeS, 'override expiry', 0, state.timeS + 30);
    validateStructure(state);
    if (encoder.encode(canonical(state)).length > MAX_EXPORT_BYTES) throw new RangeError('world state exceeds export bound');
  }
  return true;
}

async function sha256(text) {
  if (!globalThis.crypto?.subtle) throw new Error('standard Web Crypto SHA-256 is unavailable in this environment');
  const bytes = await globalThis.crypto.subtle.digest('SHA-256', encoder.encode(text));
  return [...new Uint8Array(bytes)].map(value => value.toString(16).padStart(2, '0')).join('');
}
export async function exportWorld(state) {
  validateWorld(state);
  const payload = canonical(state);
  return { schema: EXPORT_SCHEMA, encoding: 'utf-8', payload, sha256: await sha256(payload) };
}
export async function importWorld(envelope) {
  keys(envelope, ['schema', 'encoding', 'payload', 'sha256'], 'world export');
  if (envelope.schema !== EXPORT_SCHEMA || envelope.encoding !== 'utf-8' || typeof envelope.payload !== 'string' || !/^[a-f0-9]{64}$/.test(envelope.sha256)) throw new TypeError('invalid world export envelope');
  if (encoder.encode(envelope.payload).length > MAX_EXPORT_BYTES) throw new RangeError('world export exceeds byte bound');
  if (await sha256(envelope.payload) !== envelope.sha256) throw new Error('world export SHA-256 mismatch');
  const state = JSON.parse(envelope.payload);
  validateWorld(state);
  if (canonical(state) !== envelope.payload) throw new TypeError('world payload is not canonical JSON');
  return state;
}
