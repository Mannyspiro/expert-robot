# Measured terrain representation experiment

`heightfield_experiment.py` creates an original deterministic 256 × 256 float32 heightfield, retains its exact master, quantizes a uint16 derivative with explicit units/scale/offset, compares ordinary zlib compression, and verifies reconstruction error and compressed-stream readback. It also runs three analytic/reference cases and rejects five invalid input cases. No external package or data source is needed.

```bash
python -B heightfield_experiment.py --output-dir /absolute/new-output-directory
```

`REPORT.json` is the accepted local run; `terrain_preview.json` is its derivative metadata. The output directory receives the exact and derived binary representations. The 1 cm permitted error is a declared display-terrain scenario, not a universal engineering tolerance. The observed max error was about 1.953 mm. The compressed derivative plus metadata used 123,678 bytes versus 226,825 bytes for the compressed exact float32 baseline.

The derivative is lossy. Keeping the original and every comparison variant currently uses 743,719 bytes; no net storage reclamation is claimed. This is conventional quantization, not a novel codec or evidence that a glyph notation changes physical storage limits. Generation is synthetic procedural terrain, not erosion physics.

Timings are one local observation; peak process memory was not measured. See the report for exact hashes, sizes, acceptance scope and unknown values. Original script and authored metadata are MIT under the parent scoped license.
