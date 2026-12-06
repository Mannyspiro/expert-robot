# Common modular design manifest

A compact metadata contract for **replaceable design boundaries, typed interfaces and exact evidence**. It describes what a design contains and what has actually been demonstrated. It adds no scheduler, simulator, renderer, plug-in loader or physical validation.

## Examples

| Manifest | Boundary being described | Declared evidence |
|---|---|---|
| `storage_node.design.json` | Media bank, powered hub, storage host, network, reader and supply bank for the existing `node_1g` scenario. | Arithmetic bounds and contract tests. Actual storage performance, hardware qualification and thermal behavior remain unknown. The default copy-placement independence target **fails**. |
| `world_forge.design.json` | Terrain, original asset library, placement, pavilion, assembly, style and delivery seams within the existing generator. | Generated geometry, inspected renders and bounded export/reproducibility checks. These seams are not separately implemented plug-ins. Physics and interactive behavior were not demonstrated. |

Both examples reference the existing authoritative config/recipe and evidence files. They do not embed copies of those configurations. Resource values are resolved by JSON Pointer: `planned` identifies a configured assumption or computed bound; `actual` identifies a measured local execution/artifact value when available. Unknown actuals are explicitly `null`. A computed storage bound cannot be put in an `actual` slot under the same basis label.

## Contract

The required fields cover purpose, scope/version, units, evidence level, configuration references, interface types, replaceable modules, connections, assumptions, resource budgets, evidence and acceptance targets/results. A module declares named input/output ports. A connection names an output and an input sharing an exact type ID. This checks the declared boundary; it does not establish electrical, physical, protocol or software interoperability.

`replaceable: true` is a design intent. A replacement must meet its stated rule, preserve or explicitly revise interfaces, and obtain fresh evidence. Reusing a name or type does not carry over previous performance or safety results. No execution order or resource scheduling semantics are implied by the connection graph.

Evidence entries contain a local relative path, byte length and SHA-256. References select a full file with an empty `json_pointer`, or a value inside a JSON file with an ordinary RFC 6901 pointer. Hashes detect changed bytes; they do not authenticate an author. Paths resolve from the manifest directory. Preserve the sibling `storage/` and `world_forge/` layout when packaging, or deliberately rebase the evidence paths and rerun validation. Referenced source files are never executed by the validator.

Acceptance status is `pass`, `fail` or `not_evaluated`, with a target, observation and evidence references. A valid manifest may contain failed acceptance targets. Schema validity is not design acceptance. The version 1 evidence levels are `concept_only`, `arithmetic_model`, and `geometry_and_render`; physical validation is explicitly `not_performed` in this contract.

## Recorded validation

```bash
python -B validate.py
```

The recorded run uses the already installed **jsonschema 4.26.0** and Draft 2020-12. No dependency was installed. `VALIDATION.json` records the schema/example hashes, evidence-file counts, resolved references and declared acceptance counts. Besides JSON Schema validation, the helper checks local file hashes/sizes, JSON Pointers, declared units, port directions, exact type matches and finite numeric budget references. It does not rerun acceptance experiments or promote their evidence level.

To author another design, copy an example, change its identity/scope, declare only meaningful replacement boundaries, reference authoritative inputs, and retain unknowns. Version the manifest when changing interfaces or interpretation. Existing evidence must be regenerated or explicitly retained as historical whenever its source bytes change.

## License scope

The original schema, manifests, helper and authored README in this directory are **MIT**, see `LICENSE`. This license applies to the metadata authored here and does not relicense referenced files. In particular, the original Blender-Python generator is GPL-3.0-or-later; generated artwork and other referenced project materials retain their separately scoped licenses. No third-party source or asset implementation is copied into this metadata contract.
