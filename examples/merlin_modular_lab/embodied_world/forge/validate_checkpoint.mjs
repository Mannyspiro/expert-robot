/** Local validation bridge. Reads one bounded synthetic envelope; no network. */
import { importWorld } from '../core/world.mjs';

const LIMIT = 2_000_000;
try {
  let size = 0;
  const chunks = [];
  for await (const chunk of process.stdin) {
    size += chunk.length;
    if (size > LIMIT) throw new Error('envelope byte limit exceeded');
    chunks.push(chunk);
  }
  const envelope = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  const state = await importWorld(envelope);
  if (state.externalSensorSamples.some(sample => sample.source !== 'simulation'))
    throw new Error('only synthetic sensor samples may enter this archive');
  process.stdout.write(JSON.stringify({
    schema: 'merlin-world-validation/1', valid: true,
    sessionId: state.sessionId, artifactCount: state.artifacts.length,
  }) + '\n');
} catch (error) {
  process.stderr.write('Checkpoint failed local world validation.\n');
  process.exitCode = 2;
}
