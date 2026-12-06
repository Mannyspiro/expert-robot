/** Bounded local measurements only. No GPU/model/hardware performance claims. */
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { performance } from 'node:perf_hooks';
import { createWorld, energyBalance, exportWorld, importWorld, observe,
  requestProject, stepWorld } from './world.mjs';

const TICKS = 10000;
const caseName = process.argv[2];
if (caseName === '--idle' || caseName === '--project') {
  const cpuStart = process.cpuUsage(), start = performance.now();
  const state = createWorld({ sessionId: 'measured-synthetic-session' });
  if (caseName === '--project') requestProject(state, { requestId: 'module-1', kind: 'power_module' });
  let sampledPeakHeapBytes = process.memoryUsage().heapUsed;
  const loopStart = performance.now();
  for (let i = 0; i < TICKS; i++) {
    stepWorld(state, {}, 0.1);
    if (i % 100 === 0) sampledPeakHeapBytes = Math.max(sampledPeakHeapBytes, process.memoryUsage().heapUsed);
  }
  const loopWallMs = performance.now() - loopStart;
  const envelope = await exportWorld(state);
  const restored = await importWorld(envelope);
  const roundTripIdentical = (await exportWorld(restored)).sha256 === envelope.sha256;
  if (!roundTripIdentical || !energyBalance(state).conserved
      || (caseName === '--project' && state.project.status !== 'completed')) throw new Error('benchmark validity check failed');
  sampledPeakHeapBytes = Math.max(sampledPeakHeapBytes, process.memoryUsage().heapUsed);
  const cpu = process.cpuUsage(cpuStart), wallMs = performance.now() - start;
  const result = {
    case: caseName.slice(2), measurement_scope: 'local Node process; synthetic simulation; one bounded sample',
    simulated_ticks: TICKS, timestep_seconds: 0.1, simulated_elapsed_seconds: state.timeS,
    measured_total_wall_ms: wallMs, measured_simulation_loop_wall_ms: loopWallMs,
    measured_cpu_ms: (cpu.user + cpu.system) / 1000,
    measured_process_peak_rss_bytes: process.resourceUsage().maxRSS * 1024,
    sampled_peak_heap_used_bytes: sampledPeakHeapBytes, heap_sample_period_ticks: 100,
    memory_scope: 'RSS is whole isolated process lifetime peak including Node; heap is sampled, not an exact peak',
    checkpoint_payload_bytes: Buffer.byteLength(envelope.payload, 'utf8'),
    checkpoint_envelope_bytes: Buffer.byteLength(JSON.stringify(envelope), 'utf8'),
    observation_bytes: Buffer.byteLength(JSON.stringify(observe(state)), 'utf8'),
    project_completed_tick: state.project?.completedTick ?? null,
    project_artifacts: state.artifacts.length,
    energy_residual_joules: energyBalance(state).residualJ,
    checkpoint_roundtrip_identical: roundTripIdentical,
    checkpoint_sha256: envelope.sha256,
    model_calls: 0, gpu_memory_bytes: null, energy_used_by_computer_joules: null,
    financial_cost: null, hardware_validation: false,
  };
  process.stdout.write(JSON.stringify(result));
} else {
  if (caseName !== undefined) throw new Error('usage: node benchmark.mjs');
  const cases = ['--idle', '--project'].map(name => {
    const child = spawnSync(process.execPath, [fileURLToPath(import.meta.url), name], {
      encoding: 'utf8', timeout: 30000, maxBuffer: 1024 * 1024,
    });
    if (child.error || child.status !== 0) throw new Error(`bounded ${name} measurement failed: ${child.error?.message ?? child.stderr}`);
    return JSON.parse(child.stdout);
  });
  const report = {
    schema: 'merlin-embodied-local-benchmark/1', source: 'local_measurement', content_class: 'synthetic',
    runtime: { node: process.version, platform: process.platform, architecture: process.arch },
    world_source_sha256: createHash('sha256').update(readFileSync(new URL('./world.mjs', import.meta.url))).digest('hex'),
    interpretation: 'Idle control and one simulated project each execute 10,000 bounded ticks in separate processes. Wall/CPU include setup, simulation, export/import and digest round-trip. Single samples are descriptive, not a statistically supported speed comparison. No browser, renderer, model, real power system or network was measured.',
    cases,
  };
  process.stdout.write(JSON.stringify(report, null, 2) + '\n');
}
