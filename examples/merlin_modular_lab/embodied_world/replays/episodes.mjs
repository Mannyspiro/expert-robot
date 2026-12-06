/* SPDX-License-Identifier: MIT — Original synthetic episode recipes. */
export const EPISODE_SCHEMA = 'merlin-world-replay/1';
export const TICK_S = 0.1;
const common = [
  'The existing world core uses declared toy energy, heat, navigation and construction rules. These are simulation results, not measured hardware.',
  'Worker roles and homeostasis are local deterministic rules. No model calls, biological feelings or autonomous literature research occur.',
  'Solar input, precharged batteries and a wireless charging efficiency of 72% are explicit scenario assumptions. The energy ledger includes losses.'
];
const recipes = [
  {
    schema: EPISODE_SCHEMA, id: 'sun-workshop', number: '01', title: 'A little more sun',
    kicker: 'RESEARCH · BUILD · VERIFY', accent: 'mint',
    deck: 'Three sites. One new solar module. Watch the team turn a comparison into a checked construction.',
    durationTicks: 1080,
    initial: {sun: 0.85, ambientC: 28, avatarEnergyFraction: 0.7, stationEnergyFraction: 0.3, homeostasis: false},
    commands: [{tick: 0, op: 'project', requestId: 'solar-module', label: 'Request one solar module'}],
    targets: ['three_candidates', 'verified_module', 'one_output', 'energy_conserved'],
    assumptions: [...common, 'Site research compares three fixed candidate locations using a declared light-minus-cable score. It is not an LLM or real engineering design study.']
  },
  {
    schema: EPISODE_SCHEMA, id: 'find-the-charge', number: '02', title: 'Find the charge',
    kicker: 'BATTERY · NAVIGATION · RECOVERY', accent: 'amber',
    deck: 'Start at 12% energy. Merlin’s baseline rule finds the pad, takes a charge and releases the recovery goal.',
    durationTicks: 1800,
    initial: {sun: 0.9, ambientC: 26, avatarEnergyFraction: 0.12, stationEnergyFraction: 0.35, homeostasis: true},
    commands: [],
    targets: ['baseline_charge', 'battery_above_80', 'recovery_released', 'energy_conserved'],
    assumptions: [...common, 'The avatar begins at 1,440 J of 12,000 J capacity. The station begins at 7,000 J of 20,000 J capacity.',
      'The goal releases at 80% battery. Remaining on the physical charging pad continues charging; release is not a full-battery cutoff.']
  },
  {
    schema: EPISODE_SCHEMA, id: 'after-the-dark', number: '03', title: 'After the dark',
    kicker: 'POWER LOSS · WAIT · RESUME', accent: 'violet',
    deck: 'Cut the light mid-survey. Stored energy runs out, work stops, and the same project resumes when sunlight returns.',
    durationTicks: 1280,
    initial: {sun: 0.85, ambientC: 26, avatarEnergyFraction: 0.6, stationEnergyFraction: 0, homeostasis: false},
    commands: [
      {tick: 0, op: 'project', requestId: 'solar-module', label: 'Request one solar module'},
      {tick: 20, op: 'input', values: {sun: 0}, label: 'Scenario input: sunlight off'},
      {tick: 300, op: 'input', values: {sun: 0.85}, label: 'Scenario input: sunlight returns'}
    ],
    targets: ['power_wait', 'no_work_without_power', 'verified_module', 'one_output', 'energy_conserved'],
    assumptions: [...common, 'The station starts empty. Sunlight is cut after tick 20 and restored after tick 300. Stored charge is allowed to run down naturally.',
      'This episode demonstrates an energy shortage and recovery in one in-memory world. It does not claim crash recovery, grid reliability or physical power switching.']
  }
];
function freeze(value) { if(value && typeof value === 'object') {Object.values(value).forEach(freeze); Object.freeze(value);} return value; }
export const EPISODES = freeze(recipes);
export const episodeById = id => EPISODES.find(episode => episode.id === id) ?? null;
