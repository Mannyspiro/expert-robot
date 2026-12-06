# Direct model archive to Drive

Prepared, **not live-qualified**. The self-contained Colab notebook defaults to dry run and a folder placeholder. It embeds original runner code and the pinned 55-file manifest (510,310,573,012 bytes; original 48 shard names). No model/publisher code runs. No local weight file, DriveFUSE or GPU is needed.

Choose one destination, inspect the plan, then explicitly set `RUN_LIVE=True`. Authorize through official Colab authentication yourself. `google.auth.default()`/`AuthorizedSession` handle Drive; a separate anonymous session handles HF. No connected-app token is accessed. Run one kernel per destination/revision.

- Payload buffer ≤8 MiB, reads ≤64 KiB; HTTP/Python overhead is additional.
- First authorized call checks quota. Unknown/insufficient quota or upload-size limit stops; remaining bytes plus 1 GiB reserve are checked before writes and per file. This does not reserve quota against other writers.
- Inventory is scoped to exact parent/manifest/revision and must explicitly confirm a complete search. Original names appear only after provider SHA-256/size checks. Wrong/missing final hashes stop; foreign files are not overwritten.
- Partial ranges require HTTP 206 and exact Content-Range/length. HTTP 200 is accepted only for an entire file ≤8 MiB, identity encoding, exact bounded body and local full-file SHA-256. Other ignored ranges, short or oversized bodies fail.
- 308 offsets must be contiguous and within sent bytes. Interrupted acknowledgements are probed. Session URLs remain memory-only and are never reported. Whole-shard integrity relies on Drive's provider hash, not a client rolling hash.
- Same-kernel reruns retain byte offsets. After kernel loss, verified completed files skip; `.merlin-partial` files restart in place. Expired sessions also restart. No durable per-byte resume or concurrent-writer coordination is claimed.

```sh
python -B -m unittest -v test_stream_to_drive.py
python -B build_notebook.py
# Generate a private delivery copy separately:
python -B build_notebook.py --folder-id YOUR_PRIVATE_FOLDER_ID --output /chosen/private-notebook.ipynb
```

Tests use mocks. `source_probe.json` records the separately authorized public document and ≤256 KiB weight-prefix probe. Neither proves a full archive, OAuth or Drive transfer. Rate/user/network limits may stop a real run; costs, throughput and inference are unmeasured.

Primary references: [Drive uploads](https://developers.google.com/workspace/drive/api/guides/manage-uploads), [file checksums](https://developers.google.com/workspace/drive/api/reference/rest/v3/files), [quota](https://developers.google.com/workspace/drive/api/reference/rest/v3/about), [Colab auth](https://github.com/googlecolab/colabtools/blob/main/google/colab/auth.py), [AuthorizedSession](https://google-auth.readthedocs.io/en/latest/reference/google.auth.transport.requests.html). Original code/docs use the included MIT license; model licensing remains separate.
