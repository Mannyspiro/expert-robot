/** Reproduce one public synthetic simulation checkpoint; local files only. */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { createWorld, energyBalance, exportWorld, importWorld, requestProject, stepWorld } from './world.mjs';

const started = performance.now(), cpuStarted = process.cpuUsage();
const world = createWorld({ sessionId: 'forge-demo-v1' });
requestProject(world, { requestId: 'module-1', kind: 'power_module' });
while (world.project.status === 'running' && world.tick < 3000) stepWorld(world, {}, 0.1);
if (world.project.status !== 'completed') throw new Error('demo did not complete within its bounded simulation');
const checkpoint = await exportWorld(world);
const restored = await importWorld(checkpoint);
const roundTripIdentical = (await exportWorld(restored)).sha256 === checkpoint.sha256;
if (!roundTripIdentical || !energyBalance(world).conserved) throw new Error('demo integrity check failed');
const elapsedMs = performance.now() - started, cpu = process.cpuUsage(cpuStarted);
const checkpointText = JSON.stringify(checkpoint, null, 2) + '\n';
const result = {
  schema: 'merlin-embodied-demo-evidence/1', source: 'local_simulation_measurement', contentClass: 'synthetic',
  sessionId: world.sessionId, external_sensor_count: world.externalSensorSamples.length,
  world_source_sha256: createHash('sha256').update(readFileSync(new URL('./world.mjs', import.meta.url))).digest('hex'),
  checkpoint_sha256: checkpoint.sha256,
  envelope_file_sha256: createHash('sha256').update(checkpointText).digest('hex'),
  measured: {
    node_version: process.version, wall_ms: elapsedMs, cpu_ms: (cpu.user + cpu.system) / 1000,
    process_peak_rss_bytes: process.resourceUsage().maxRSS * 1024,
    memory_scope: 'whole local Node process lifetime including runtime; no renderer or model',
    checkpoint_payload_bytes: Buffer.byteLength(checkpoint.payload, 'utf8'),
    checkpoint_file_bytes: Buffer.byteLength(checkpointText, 'utf8'),
    model_calls: 0, gpu_memory_bytes: null, host_electricity_joules: null, financial_cost: null,
  },
  simulated: {
    elapsed_seconds: world.timeS, bounded_ticks: world.tick, timestep_seconds: 0.1,
    terminal_status: world.project.status,
    counts: { bots: world.bots.length, surveyed_sites: world.project.survey.results.length,
      completed_stages: world.project.build.stageIndex, active_modules: world.constructions.filter(item => item.active).length,
      artifacts: world.artifacts.length, receipts: world.projectReceipts.length, events: world.events.length },
    selected_site: world.project.selected.id, solar_area_m2: world.solar.totalAreaM2,
    energy_balance: energyBalance(world),
    final_avatar: { position_m: world.player.position, energy_joules: world.player.energyJ,
      temperature_c: world.player.temperatureC, fatigue: world.player.fatigue, goal: world.player.goal },
    final_station_energy_joules: world.station.energyJ,
    checks: world.artifacts[0].content.checks,
  },
  roundtrip_payload_identical: roundTripIdentical,
  limits: 'Synthetic toy model; no LLM research, biological validation, actual apparatus, production job, or authenticated history.',
};
writeFileSync(new URL('./demo_checkpoint.json', import.meta.url), checkpointText);
writeFileSync(new URL('./demo_results.json', import.meta.url), JSON.stringify(result, null, 2) + '\n');
process.stdout.write(JSON.stringify(result, null, 2) + '\n');
