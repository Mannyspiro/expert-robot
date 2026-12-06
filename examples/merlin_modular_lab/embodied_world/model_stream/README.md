# Direct model archive to Drive

Prepared, **not live-qualified**. The self-contained Colab notebook defaults to dry run, an unknown cost estimate and a folder placeholder. It embeds the original local policy guard, frozen registry, runner and exact pinned 55-file manifest (510,310,573,012 bytes; original 48 shard names). No model/publisher code runs. No local weight file, DriveFUSE or GPU is needed.

Choose one destination and inspect the full plan. Keep `ESTIMATED_EXTERNAL_USD=None` if incremental external cost is unknown: live admission refuses. Only declare numeric `0` when the account/runtime/transfer arrangement supports that estimate; `EXTERNAL_SPEND_CAP_USD` must remain `0`. A declaration is **not provider billing enforcement or a billing receipt**; actual external cost remains unknown. The notebook does not verify billing tier, paid-plan status or compute-unit consumption and makes no purchases. Prefer a free CPU runtime with no paid compute units or purchased resources. No automatic fallback to paid compute is provided.

When ready, explicitly set `RUN_LIVE=True`. Exact model/revision/MIT license hash, complete archive bytes and SHA-256 of the **raw manifest bytes** must pass the sibling `model_policy/policy.py` guard before Colab imports/authentication and before every live run. Parsed entries are checked against those same bytes; passing an approved manifest alongside different transfer entries fails. Missing admission fields, altered bytes, nonzero/unknown cost or a nonzero/unknown cap make no Drive/HF request. The source runner loads only our local sibling guard; no remote guard or arbitrary admission callback is accepted. Dry run stays offline and is not admission.

Authorize through official Colab authentication yourself. `google.auth.default()`/`AuthorizedSession` handle Drive; a separate anonymous session handles HF. No connected-app token is accessed. Run one kernel per destination/revision. The notebook embeds the same original guard/registry, so it does not need sibling files. Source use requires both `model_stream/` and `model_policy/`.

- Payload buffer ≤8 MiB, reads ≤64 KiB; HTTP/Python overhead is additional.
- First authorized call checks quota. Unknown/insufficient quota or upload-size limit stops; remaining bytes plus 1 GiB reserve are checked before writes and per file. This does not reserve quota against other writers.
- Inventory is scoped to exact parent/manifest/revision and must explicitly confirm a complete search. Original names appear only after provider SHA-256/size checks. Wrong/missing final hashes stop; foreign files are not overwritten.
- Partial ranges require HTTP 206 and exact Content-Range/length. HTTP 200 is accepted only for an entire file ≤8 MiB, identity encoding, exact bounded body and local full-file SHA-256. Other ignored ranges, short or oversized bodies fail.
- 308 offsets must be contiguous and within sent bytes. Interrupted acknowledgements are probed. Session URLs remain memory-only and are never reported. Whole-shard integrity relies on Drive's provider hash, not a client rolling hash.
- Same-kernel reruns retain byte offsets. After kernel loss, verified completed files skip; `.merlin-partial` files restart in place. Expired sessions also restart. No durable per-byte resume or concurrent-writer coordination is claimed.

```sh
python -B -m unittest -v test_stream_to_drive.py test_policy_integration.py
python -B build_notebook.py
# Generate a private delivery copy separately:
python -B build_notebook.py --folder-id YOUR_PRIVATE_FOLDER_ID --output /chosen/private-notebook.ipynb
```

The 16 original protocol tests isolate admission only with `unittest.mock.patch`; seven independent integration tests use the real frozen guard and mock only provider/auth boundaries. `POLICY_INTEGRATION_VERIFICATION.json` binds the current files and results. Older `VERIFICATION.json`, `INDEPENDENT_REVIEW.json`, `HANDOFF.json` and `TEST_RESULTS.txt` remain historical snapshot receipts, not checksums for this revision.

`source_probe.json` records the separately authorized public document and ≤256 KiB weight-prefix probe. Neither that probe nor mocked integration tests prove a full archive, OAuth or Drive transfer. No real authorization or provider transfer was performed for this policy integration. Rate/user/network limits may stop a real run; costs, throughput and inference are unmeasured. Colab resources and session lifetime are not guaranteed; this archive may require restarts and may not complete within an available session. Existing account storage is distinct from free execution.

Primary references: [Drive uploads](https://developers.google.com/workspace/drive/api/guides/manage-uploads), [file checksums](https://developers.google.com/workspace/drive/api/reference/rest/v3/files), [quota fields](https://developers.google.com/workspace/drive/api/reference/rest/v3/about), [current Drive API quotas and usage limits](https://developers.google.com/workspace/drive/api/guides/quotas), [Colab resource and lifetime FAQ](https://research.google.com/colaboratory/faq.html), [Colab auth](https://github.com/googlecolab/colabtools/blob/main/google/colab/auth.py), [AuthorizedSession](https://google-auth.readthedocs.io/en/latest/reference/google.auth.transport.requests.html). Original code/docs use the included MIT license; model licensing remains separate.
