# Private demo media library

The gallery at `/#library` is a curated selection of public/synthetic work, not an inventory of every earlier Merlin artifact. Its catalog is `src/library.json`. Current entries include one draft recording, its prepared animation, the existing Math Worlds experiment and the separate reproducible diffusion study. No private Drive contents, business information, operational host paths or credentials are included.

## Storage choice

The initial MP4 and PNG total 606,693 bytes and are bundled into the existing private Sites Worker. This avoids adding a storage service, billing configuration or upload endpoint for a tiny collection. The build verifies exact hashes and sizes and rejects bundled media beyond 2 MiB. The Site's source Git repository retains the approved delivery copies; GitHub can retain the catalog, provenance and source references. Do not put unreviewed masters in a public repository or link a private demo to a publicly served bucket.

When the collection exceeds the bundle ceiling, move approved delivery files to private object storage (Sites R2 or an existing qualified private OCI bucket). Serve an exact catalog allowlist through authenticated same-origin routes with Range support. Do not expose bucket listings, arbitrary keys, public share links or production file paths. Before enabling uploads or a provider, verify its actual account allowance, byte/request/egress ceilings, backup, access and deletion behavior. No R2/OCI object bucket or new cost allowance is created by this version.

GitHub is well suited to a versioned catalog, source scenes, compact thumbnails, licenses and checksum evidence. Avoid committing growing video masters repeatedly into ordinary Git history. Git LFS/Release assets are possible archival choices, but quota and access behavior must be checked; they are not automatically private streaming infrastructure for Site invitees.

## Admission and lifecycle

- Locate the original and record provenance, content classification, exact licensing/commercial redistribution rights, revision, byte count and hash. User-created media is distinct from third-party source material.
- Review the actual artifact for business/identity/credential leakage. Public/synthetic content review and artistic/scientific approval are separate. Keep draft labels and review limitations visible.
- Produce a compact delivery copy only when needed; prefer an existing adequate encode. Do not overwrite originals. Add duration, codec, resolution, captions/transcript or explanatory description and relevant limitations.
- Verify the same-origin media route, seeking/Range behavior and named-viewer access. Video uses `preload=none`, no autoplay, and one player, with no inference or remote rendering. Pause when hidden or closed. Catalog filtering is local.
- Deduplicate by hash, version catalogs, and retain verified evidence. Keep limits across storage, memory, runtime resources, capability/quality and goal benefit. Do not infer provider remaining balance from file sizes.
- Delete only Merlin-related files after verified backup integrity and restore/readback. This change deletes nothing. Original WebM and prior revisions remain unchanged.

## Recording scope

The revision-5 recording is 408,628 bytes, H.264, 1280×720, 31.983333 seconds, no audio stream. SHA-256: `1be3a5fd82bd8ba081d191564fc5699bdc02710ca3dd6df066b22e7dbb3aee62`. It is approximately 75% smaller than the 1,623,905-byte WebM source. Prior full decode and sampled-frame review passed. It remains a draft below the prior artistic approval threshold; real-time motion/reading-pace review was incomplete. The demo presents it as a draft archive item, not a newly approved finished film.

Broader historical media has not been located or qualified. Private Drive ingestion remains subject to the standing qualified-Titan content route. The library adds no production runtime file browser, model call or storage introspection endpoint.
