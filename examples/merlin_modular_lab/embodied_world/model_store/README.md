# Restore the model storage pilot

Download **`model-parts.json` and all ten parts** into the same folder. Keep their exact names: `Qwen3-0.6B-Q8_0.gguf.part0001` through `.part0010`. Put `restore_model.py` there too, then run:

```sh
python3 restore_model.py model-parts.json
```

The script uses only Python's standard library (Python 3.8 or later). It does not download anything, load a model runtime, perform inference or execute weights. On Windows, `python` may be the command instead of `python3`.

A successful run prints one JSON receipt with `status: "restored"`, the output filename, byte count, SHA-256 and verified part count. The output is **`Qwen3-0.6B-Q8_0.gguf`**, **639,446,688 bytes**. The manifest's expected whole-file SHA-256 is:

```text
9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031
```

Run the same command again to verify and reuse the finished output. It returns `status: "already_verified"` and `parts_verified: 0`; the finished file is checked in full, so the parts are not needed for that skip. A different existing output is refused and preserved. Move that unrelated file yourself if you intend to restore here.

To write the result into a different **existing** directory:

```sh
python3 restore_model.py /path/to/downloads/model-parts.json --output-dir /path/to/models
```

## What is verified

The tool validates the schema, safe single filenames, exact ordered part suffixes, part count, per-part size schedule, total size and lowercase SHA-256 fields. Duplicate filenames, duplicate JSON keys, path traversal, symlink files and directory files are rejected. It reads at most **1 MiB at a time** for model data; the small manifest has a 1 MiB bound. Additional provenance fields are retained in the manifest but do not execute code or affect reconstruction.

Every part's size and hash are checked while copying to a uniquely named `.partial` file in the destination directory. The complete size and hash must then match. The script flushes and `fsync`s the temporary file, publishes using `os.replace`, syncs the directory on POSIX, and streams the finished file again for readback verification. Only then does it report success. SHA-256 checks byte integrity against the downloaded manifest; the manifest remains the reference for expected bytes.

An operating-system lock prevents concurrent copies of this tool from restoring the same output. Its tiny `.<artifact>.restore.lock` file remains in place and is safe to leave there; the OS releases its lock when the process ends. Do not run other tools that write or replace the target filename during restoration. Normal errors clean up temporary files, and a failed readback removes this attempt's published output. A process killed mid-copy can leave a uniquely named `.partial` file; it is not the model artifact and can be removed after no restore is running. Restart the command to reconstruct from the available parts. Byte-prefix continuation is deliberately not implemented; an already complete verified output is skipped.

Keep enough destination space for the assembled model—about **639.4 MB** in addition to the downloaded parts when they share a filesystem. Model bytes are streamed, so they are not held in RAM. The tool's success reports byte reconstruction only, not inference capability, model quality, license validation or physical storage qualification. The existing manifest identifies the pilot source and license; this tool does not modify that manifest or the part files.

## Tiny-fixture tests

From this folder:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_restore_model.py
```

The tests create and remove small synthetic fixtures. They cover correct assembly/idempotence, corruption, swapped or reordered parts, missing parts, both hash levels, duplicates, inconsistent sizes, traversal, unsafe file types, bounded reads, existing-output preservation, atomic-publication failure, failed readback and concurrent restore refusal. The actual 639 MB Drive round trip is a separate parent-owned validation.

Original restore code, test code and this documentation are MIT licensed under the surrounding project's original-code scope. They do not change the model's own license.
