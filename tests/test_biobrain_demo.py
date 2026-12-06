"""Browser codec interoperability via pure Node execution, without a browser.

The test extracts the actual HTML encoder and passes its output to the production
Python film-roll reader. Node 18+ web primitives are required; no npm packages,
network calls, UI automation, or model runtime are used.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from merlin.biobrain import FilmRoll


_HTML = Path(__file__).resolve().parents[1] / "docs" / "merlin" / "biobrain_demo.html"
_NODE = shutil.which("node")
_HARNESS = r"""
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const html = fs.readFileSync(process.argv[1], 'utf8');
const source = html.match(/<script id="merlin-film-roll-codec">([\s\S]*?)<\/script>/)[1];
const encode = new Function(source + '\nreturn encodeMerlinFilmRoll;')();
const rawEncode = new Function('CompressionStream', source + '\nreturn encodeMerlinFilmRoll;')(undefined);
(async () => {
  let seed = 42;
  const control = new Uint8Array(4096);
  for (let i=0; i<control.length; i++) {
    seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
    control[i] = seed & 255;
  }
  const repeated = new TextEncoder().encode('Synthetic 🐜 fly memory: αβγ. '.repeat(80));
  const episodes = [
    {episode_id:'empty', payload:new Uint8Array(), tags:[], summary:null},
    {episode_id:'unicode', payload:repeated, tags:['μνήμη','synthetic'], summary:'Lossy 🐜 summary'},
    {episode_id:'duplicate', payload:repeated.slice(), tags:['duplicate'], summary:''},
    {episode_id:'control', payload:control, tags:['control'], summary:null}
  ];
  const compressed = await encode(episodes), raw = await rawEncode(episodes), empty = await encode([]);
  assert.equal(compressed.manifest.frames.length, 3);
  assert(compressed.manifest.frames.some(f => f.codec === 'zlib'));
  assert(compressed.manifest.frames.some(f => f.codec === 'raw'));
  assert(raw.manifest.frames.every(f => f.codec === 'raw'));
  for (const [name, pack] of [['mixed',compressed], ['raw',raw], ['empty',empty]])
    fs.writeFileSync(path.join(process.argv[2], name+'.mbr'), pack.bytes);
  fs.writeFileSync(path.join(process.argv[2], 'expected.json'), JSON.stringify(
    episodes.map(e => ({...e, payload:Buffer.from(e.payload).toString('base64')}))));
  await assert.rejects(() => encode([episodes[0], episodes[0]]), /Duplicate/);
  await assert.rejects(() => encode([{...episodes[0], tags:Array(17).fill('x')}]), /tags/);
  await assert.rejects(() => encode([{...episodes[0], summary:'a'.repeat(2001)}]), /summary/);
  await assert.rejects(() => encode([{...episodes[0], summary:'\ud800'}]), /summary/);
  await assert.rejects(() => encode([{...episodes[0], episode_id:'../bad'}]), /identifier/);
  await assert.rejects(() => encode([{...episodes[0], episode_id:'bad\n'}]), /identifier/);
  await assert.rejects(() => encode([{...episodes[0], payload:new Uint8Array(4*1024*1024+1)}]), /Payload/);
  console.log(JSON.stringify({invalid_inputs_rejected:7, mixed_bytes:compressed.bytes.length}));
})().catch(e => { console.error(e); process.exitCode = 1; });
"""


@unittest.skipUnless(_NODE, "Node is required to execute the HTML's pure encoder")
class BrowserFilmRollCompatibilityTests(unittest.TestCase):
    def test_actual_html_encoder_is_readable_by_python(self):
        with tempfile.TemporaryDirectory() as directory:
            completed = subprocess.run(
                [_NODE, "-e", _HARNESS, str(_HTML), directory],
                text=True, capture_output=True, timeout=30, check=True,
            )
            report = json.loads(completed.stdout)
            self.assertEqual(report["invalid_inputs_rejected"], 7)
            root = Path(directory)
            expected = json.loads((root / "expected.json").read_text())
            for name in ("mixed", "raw"):
                with self.subTest(encoding=name):
                    path = root / (name + ".mbr")
                    roll = FilmRoll(path, expected_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    self.assertEqual(list(roll.episodes), [e["episode_id"] for e in expected])
                    self.assertEqual(len(roll.frames), 3)
                    for episode in expected:
                        key = episode["episode_id"]
                        self.assertEqual(roll.retrieve(key), base64.b64decode(episode["payload"]))
                        self.assertEqual(roll.episodes[key]["tags"], episode["tags"])
                        self.assertEqual(roll.episodes[key]["summary"], episode["summary"])
            path = root / "empty.mbr"
            roll = FilmRoll(path, expected_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(len(roll.episodes), 0)


if __name__ == "__main__":
    unittest.main()
