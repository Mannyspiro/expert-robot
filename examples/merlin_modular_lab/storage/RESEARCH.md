# Small storage-node concept: feasibility and next evidence

**Research date:** December 5, 2026 (America/Phoenix). **Scope:** concept only; the user owns none of the proposed hardware. Public primary sources and arithmetic were reviewed. No purchase, installation, device access, formatting, administrative change, or hardware benchmark occurred.

## Recommendation

The concept is feasible as a small storage appliance. Start with the fewest drives that meet capacity and recovery needs, then add parallelism when measurements show a bottleneck. Six USB sticks do not automatically improve throughput, durability, or cost per recoverable terabyte.

There are two distinct useful designs:

| Design | Data path | Consequence |
| --- | --- | --- |
| Direct-attached storage (DAS) | PC → powered **data** hub/enclosure → drives | The PC manages files. A second computer inside the enclosure is unnecessary for basic storage expansion. |
| Network storage node | PC → Ethernet → mini computer → drives | The mini computer manages storage and exports a file service. Multiple nodes can have independent power and retained copies. |
| USB peripheral appliance | PC → USB device-capable computer → backing storage | Requires a USB Device Controller and supported gadget/device mode. An ordinary mini-PC host port cannot simply be connected as a disk to another PC. |

USB-IF explicitly distinguishes power-only chargers from hosts, devices, and data-capable hubs. A charging block supplies power but does not create a storage data path. USB-C connector shape or a high charging wattage establishes neither data speed nor device-mode capability. Linux's gadget documentation requires a USB Device Controller for peripheral functions. Ethernet is the straightforward connection between ordinary computers. [S2, S4]

## Closest existing designs

These are architectural prior art, not a buy list.

- **TerraMaster D6-320:** six SATA HDD/SSD bays, one USB 3.2 Gen 2 10 Gbps connection, independent disks, and no network interface. Its current specification lists no hardware RAID. The publisher reports up to 1,016 MB/s read and 986 MB/s write with six SSDs; these are vendor results, not measurements here. [S8]
- **QNAP TBS-464:** a compact networked appliance with four M.2 NVMe Gen3 x2 slots and two 2.5 GbE ports. It demonstrates that a small computer, parallel SSDs, and networking already fit a portable enclosure. [S9]
- **Plugable USB3-HUB7C:** an example of a real powered data hub: seven USB 5 Gbps downstream ports, a USB upstream cable, and a 36 W adapter. Five ports are specified at 5 V/0.9 A and two charging-capable ports at 5 V/1.5 A. Per-port maxima must be considered together with the whole adapter and hub power budget. [S3]

A testable Merlin differentiator would be **lower total cost and energy per verified, recoverable TB**, with clear copy placement, checksum evidence, bounded archive retrieval, and simple expansion. Packaging six drives is not itself a novelty claim; no patentability conclusion is made.

## Bandwidth and power bounds

All drives on one upstream hub link share that link. Extra ports increase attachment count and capacity, not the upstream ceiling. Several computer ports may also share a controller or another internal link. USB-IF lists 5, 10, and 20 Gbps USB 3.2 transfer rates and says mixed-capability links operate at their lowest common capability. [S1]

For a network read, a useful bound is:

`throughput ≤ min(drives, USB/controller, node CPU, node NIC, switch path, client NIC, client storage)`

The following are **raw signaling-rate ceilings**, derived by dividing bits by eight. Encoding, protocol, filesystem, CPU, and device overhead lower real payload throughput. The copy-time column assumes exactly 4,000,000,000,000 bytes and no overhead.

| Assumed link | Raw ceiling, decimal MB/s | Absolute optimistic time for 4 TB |
| --- | ---: | ---: |
| USB 5 Gbps | 625 | 1.78 hours |
| USB 10 Gbps | 1,250 | 0.89 hours |
| Ethernet 1 Gbps | 125 | 8.89 hours |
| Ethernet 2.5 Gbps | 312.5 | 3.56 hours |
| Ethernet 10 Gbps | 1,250 | 0.89 hours |

Six equally active drives on a 5 Gbps link cannot each obtain 625 MB/s; an equal division of the raw ceiling is about 104 MB/s per drive, before overhead. A node with a 1 GbE uplink cannot deliver USB's 5 Gbps to a remote client. Six nodes also cannot overcome a single 1 GbE client bottleneck. Two NICs do not automatically double one transfer; aggregation requires a suitable protocol, topology, and configuration.

Power must satisfy each port's negotiated limit and the aggregate budget:

`sum(drive peak power) + hub/controller power + conversion losses ≤ available supply power`

For illustration only, six devices drawing 5 V × 0.9 A need 27 W before hub consumption and losses. Their actual startup peaks are unknown. The node itself, networking, and cooling may use separate supplies. Adapter wattage is a maximum capability, not measured wall consumption. Provide a ventilated enclosure and test temperatures under concurrent I/O.

## Media and software choices

| Medium | Useful role | Evidence to require |
| --- | --- | --- |
| USB flash stick | Small portable copies or a low-cost experiment | Exact model's sustained-write behavior, endurance information if available, thermal limits, stable identity, and recovery behavior. Do not infer these from peak read speed. |
| External SSD | Simple prototype or portable archive | SSD rating plus enclosure/bridge compatibility, cooling, power, actual negotiated protocol, and health/discard visibility. |
| Internal SATA SSD | Modest parallel storage | Available SATA ports/controller bandwidth, power, and per-drive endurance. It avoids a USB bridge per drive. |
| Internal NVMe SSD | Higher local I/O where justified | Actual PCIe lanes/link sharing, cooling, power, and network demand. Connector count alone does not establish independent bandwidth. |

The distinction is device engineering and evidence, not merely the NAND label. As a concrete endurance example, Samsung specifies its 1 TB 870 EVO at 600 TBW or five years, whichever comes first, and states that TRIM requires OS support. This is that model's warranty specification, not a predicted lifespan for every SSD or a comparison measurement against an unspecified USB stick. [S7]

**UASP and TRIM are separate capabilities.** A manufacturer's enclosure sheet can list UASP, TRIM, and SMART independently; StarTech's reviewed USB4 enclosure does so. Linux also supports device-specific quirks that can prevent binding the UAS driver. Therefore, “USB 3” or “UASP supported” alone does not prove end-to-end discard or health-command support. [S6, S15]

After hardware selection, read-only inspection can check actual topology/driver binding and advertised discard capability. The official `lsblk -D` documentation covers TRIM/UNMAP capability reporting; a reported capability is not proof that a particular bridge performs every command correctly. No TRIM operation or kernel quirk change is proposed here. [S5]

## Capacity, recovery, and failure domains

For equal drives of capacity `C`, six drives have `6C` raw capacity. Two copies consume twice the storage; a conceptual four-data/two-parity layout has nominal useful capacity `4C`. Filesystem metadata, allocation effects, retained versions, and free space reduce these figures. Ceph documents the general erasure-code space factor `(k+m)/k` and explicitly connects durability to the chosen failure domain. [S12]

| Hypothetical inventory | Raw capacity | Two-copy nominal capacity | With an **assumed** 20% operating reserve |
| --- | ---: | ---: | ---: |
| Six 1 TB devices | 6 TB | 3 TB | 2.4 TB |
| Six 2 TB devices | 12 TB | 6 TB | 4.8 TB |

The reserve is a planning assumption, not a filesystem rule. TB means decimal bytes; 4 TB is approximately 3.64 TiB. Compression savings are excluded until measured.

A hub, power brick, USB controller, enclosure, or host can interrupt every attached drive together. To tolerate loss of a node, retained copies or parity fragments must be placed across appropriate independent nodes; six drives behind one hub are not six independent node failure domains. A 4+2 layout distributed by host would require at least six distinct host domains for one shard per host, before operational spare capacity.

RAID/mirroring helps with specified component failures. It does not preserve an older file after an accidental deletion or protect all copies in one enclosure from enclosure loss. Keep separately retained backups and test restoration. Checksums detect corruption; repair additionally needs good redundant data. OpenZFS documents both this distinction and periodic scrubbing. [S10]

## Storage types and the accordion/film-roll idea

Start with ordinary files on a supported filesystem and a small index/manifest. Keep exact originals distinct from summaries. A practical archive record includes schema version, content hash, original size, codec, packed offset/length, and copy locations.

Use immutable bounded packs for small related records. Avoid a dependency chain in which restoring one record requires replaying an entire archive. The established Zstandard seekable format already uses independently compressed frames plus a jump table. Smaller frames improve selective reads but increase metadata and usually reduce compression opportunity; this is a tradeoff to measure, not a new compression guarantee. No new codec dependency is required merely to test the storage layout. [S14]

Choose formats by workload:

- Exact documents, model weights, and media: preserve their original binary form; measure compressibility before adding another compressed copy.
- Small structured events: a simple index and appendable records, packed only when justified.
- Repeated or revised text: compare independent compression with bounded delta/checkpoint packs, counting originals, indexes, and every retained copy.
- Summaries and embeddings: derived retrieval aids, with provenance back to exact source data.

OpenZFS can add filesystem-level checksums and redundancy when requirements justify operating it. Compression and record-size tuning are workload-dependent, and changes have specific effects on new writes/files. Leave global deduplication off until duplicate volume and index cost justify it. Do not turn on multiple reduction layers without measuring total retained bytes and read cost. [S10, S11]

Ceph or MinIO is unnecessary for the first node. Distributed erasure coding adds placement, recovery, and operating complexity. The current MinIO **AIStor** documentation recommends directly attached JBOD storage and XFS for its production product; that enterprise guidance is not a minimum specification for this low-cost idea or evidence that a large platform should be installed. [S12, S13]

## Cost model and progressive stages

Use `total cost = host + drives + enclosure/hub + power/cooling + cables/network share + backup target + energy + replacement/operating effort`. Compare cost against **recoverable usable capacity**, not the sum of drive labels.

Energy arithmetic: `annual kWh = average watts × 8.76`. At an explicitly hypothetical $0.15/kWh, a 20 W average costs $26.28/year and 40 W costs $52.56/year. These are assumptions, not local electricity quotes or device measurements. No current purchase prices were collected.

1. **Now:** model capacity, link limits, power, and total cost with assumptions; define a useful workload such as verified immutable research packs.
2. **First hardware experiment:** one ordinary host, a verified powered data path, and one or two suitable drives. No RAID or distributed storage layer.
3. **Useful appliance:** enough SSD capacity, cooling, visible health/integrity checks, and an independently retained backup. Add Ethernet if sharing is needed.
4. **Second node:** verify cross-node copies and restoration before pooling capacity. Maintain explicit failure-domain placement.
5. **Later scale:** consider distributed storage only when uptime, concurrency, or fleet size makes a simpler design inadequate.

### One tiny future non-destructive experiment

After hardware is selected, use new, uniquely named test directories on already formatted, mounted volumes. Generate a small public/synthetic fixture with both repetitive and pseudorandom bytes; cap writes at **256 MiB per drive, 512 MiB total**. Create files exclusively without overwriting, flush normal file writes, reread, and compare SHA-256. Compare one stream with two concurrent streams and record aggregate rate, errors/resets, observed driver/link, and temperatures if exposed.

Require exact hash matches and no I/O errors for this initial check. Record cache effects; this small test cannot establish sustained speed, endurance, power-loss durability, or data-center reliability. Do not format devices, write raw block devices, pull power, disable caches, run discard, or change administrator settings. Only after that result should a bounded network-copy variation be considered.

## Primary-source register: exact supported claims

All sources were inspected on the research date. Manufacturer performance figures are published claims; no physical results were measured here.

| ID | Authoritative source URL | Exact claim used |
| --- | --- | --- |
| S1 | https://usb.org/usb-32-0 | USB 3.2 has 5/10/20 Gbps rates; mixed-capability connections operate at the lowest common capability. |
| S2 | https://www.usb.org/sites/default/files/USB-C%20Product%20Matrix%202022%2008%2003.pdf | USB-IF distinguishes chargers without USB data capability from USB hosts, devices, hubs, and dual-role data products. |
| S3 | https://plugable.com/products/usb3-hub7c/ | This real seven-port USB data hub specifies a 36 W adapter, an upstream cable, five 0.9 A ports, and two 1.5 A charging-capable ports. |
| S4 | https://docs.kernel.org/usb/gadget_configfs.html | A Linux USB gadget requires a USB Device Controller and can expose functions such as mass storage to a host. |
| S5 | https://man7.org/linux/man-pages/man8/lsblk.8@@util-linux.html | `lsblk --discard` reports device discard capabilities including TRIM/UNMAP. |
| S6 | https://media.startech.com/cms/pdfs/1usb4-nvme-enclosure_datasheet.pdf | This enclosure separately advertises UASP, TRIM, and SMART support; these are distinct specification entries. |
| S7 | https://download.semiconductor.samsung.com/resources/data-sheet/Samsung_SSD_870_EVO_Data_Sheet_Rev1.1_230509_10129500071091.pdf | 870 EVO 1 TB: 600 TBW and five-year limited warranty, whichever comes first; TRIM needs OS support. |
| S8 | https://www.terra-master.com/pages/d6-320-specification | D6-320: six SATA bays, USB 10 Gbps, single-disk mode, no network interface; stated six-SSD read/write maxima 1,016/986 MB/s. |
| S9 | https://www.qnap.com/en/product/tbs-464/specs/hardware | TBS-464: four M.2 NVMe Gen3 x2 slots and two 2.5 GbE ports in a compact NAS. |
| S10 | https://openzfs.github.io/openzfs-docs/Basic%20Concepts/Data%20Storage/Checksums.html | ZFS detects corruption with checksums and repairs when suitable redundancy/good copies are available; scrubs check latent corruption. |
| S11 | https://openzfs.github.io/openzfs-docs/man/master/7/zfsprops.7.html | Documents compression, record-size behavior, and deduplication properties, including dedup being off by default. |
| S12 | https://docs.ceph.com/en/tentacle/rados/operations/erasure-code/ | Defines k data/m parity chunks, space/repair tradeoffs, and failure-domain placement; redundancy is not determined by drive count alone. |
| S13 | https://docs.min.io/aistor/reference/aistor-server/requirements/storage/ | Current AIStor guidance prefers direct-attached JBOD and XFS for that product's performance and behavior at scale. |
| S14 | https://github.com/meta/zstd/blob/dev/contrib/seekable_format/README.md | Seekable Zstandard uses independently compressed frames and a jump table; frame size trades read amplification against compression and metadata. |
| S15 | https://docs.kernel.org/6.15/admin-guide/kernel-parameters.html | Linux documents device-specific USB storage quirks, including IGNORE_UAS, so actual protocol binding must be checked. |
