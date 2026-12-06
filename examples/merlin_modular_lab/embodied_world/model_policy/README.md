# Commercial and cost admission policy

`policy.json` is the UI/source allowlist. `validate_model` admits only an exact approved archive manifest, model revision, license digest/label and full selected byte count, with explicit zero incremental external cost and zero spending cap. Unknown costs fail; no paid API or compute operation is admitted. A caller's estimate is not a billing receipt: the execution adapter must also enforce its provider/account budget.

MIT/Apache-2.0 model licensing does not make hardware, storage, electricity or inference free. Keep the pinned license/notices and honor their conditions; the license audit is informative, not a deployment receipt. Qwen4 is an inert archive subset, not a complete runtime. The pilot's weights, README and LICENSE have now been verified through actual archive readback; none were executed.

All inference is currently denied. No real host/resource qualification provider exists, and a Boolean cannot replace one. Status/read/cancel operations remain outside this model-execution guard.

Run `python -B -m unittest -v test_policy.py`. No downloads or model calls occur.

The integration is implemented in `../model_stream/stream_to_drive.py` and its self-contained `Stream_DeepSeek_to_Drive.ipynb`. The guard checks exact original manifest bytes and explicit cost fields **before notebook authentication and before every live Runner request**. Unknown cost defaults remain `None`; quota and checksum checks remain in place. Mock integration tests and an independent review cover this boundary. A complete authenticated frontier archive transfer has not been performed or qualified. The declared zero estimate and spending cap do not enforce a provider's billing system.

The older filesystem/mount live route in `../model_research/` is retired: its public live API, CLI flag and notebook live cell refuse before I/O or authentication. Planning and explicitly requested read-only verification remain. See `../model_research/FILESYSTEM_ROUTE_RETIREMENT.json` for the current source/document hashes. Earlier review receipts and the immutable historical research zip retain their original snapshot scope; they do not authorize executing an older ungated downloader.
