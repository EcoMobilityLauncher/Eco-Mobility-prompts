# Eco Mobility Product Design Capability v2.1.0

Standalone, offline, provider-agnostic toolkit for conceptual product visualization of eco-mobility vehicles.

## Important

- **Conceptual visualization only.** Never invents structural ratings, electrical specifications, or manufacturing tolerances.
- Original DESCRIPTORS, branding and prompt structure preserved from EcoMobilityLauncher/Eco-Mobility-prompts.
- Public-safe material only. Proprietary mechanisms stay in private storage.

## Install (clean / offline)

```bash
cd design-capability
pip install -e .
# or: PYTHONPATH=. python -m eco_mobility.cli --help
```

## CLI (no internet, no paid models)

```bash
eco-mobility list-categories
eco-mobility list-components
eco-mobility build --category "Electric Bicycles" --variation "Urban Commuter" --voltage 48 --capacity 14 --multi-view --json
eco-mobility family --category "Cargo Bikes and Trikes" --variation "Front-Loader Cargo Trike" --voltage 48 --output family.json
eco-mobility compat --components battery_enclosure,motor_mounting,wiring_layout
```

### Validate before building

```bash
eco-mobility validate --spec '{"category":"Electric Bicycles","variation":"urban commuter"}'
eco-mobility validate --file spec.json
```

Choose exactly one input. Exit status 0 means the specification is usable by
the prompt builder; status 2 means the input, selection, or catalog is invalid.
Validation prints a JSON result for a supplied input. Category names match the
catalog exactly; variation names are case-insensitive. Unknown component and
descriptor IDs are errors, not silently dropped. The packaged catalogs are
required; missing or malformed data does not substitute an incomplete catalog.
Outputs remain conceptual; validation does not certify user-supplied ratings.

## Features

- Deterministic package_id / family_id (content-addressed)
- Reproducible prompt generation
- Cross-view consistency checks
- Structured component compatibility (known vs unvalidated)
- Optional Meshy formatting adapter (offline), installed with the package: `from eco_mobility.adapters.meshy import format_for_meshy, format_batch_for_meshy`
- Export packages for catalogs, preliminary BOMs (conceptual), assembly/service docs, commercial presentations, and CHJ/SAM mechanism reuse via existing interfaces

## Artifact integrity

The existing package and family IDs stay stable. They are not file checksums.
New design, family and export results also include
`artifact_integrity: {schema, kind, digest}`. Verify a saved result offline:

```bash
eco-mobility verify --file artifact.json --kind design
eco-mobility verify --file artifact.json --expected-digest "sha256:<recorded hex>"
```

The v1 digest is full SHA-256 over the UTF-8 bytes of
`{"schema":"eco-mobility-artifact.v1","kind":...,"payload":...}`
serialized with Python 3 JSON: keys sorted by Unicode code point, separators
`(",", ":")`, Unicode left unescaped where JSON permits, and only finite JSON
values. The payload includes every top-level field except
`artifact_integrity`, including nested items and their receipts. Whitespace
and object-key order in the saved file do not matter; array order does. This
is not an assertion of RFC 8785 numeric canonicalization. Legacy entries
without a receipt require separate provenance; an export checksum does not
retroactively make them independently verified.

A matching embedded checksum checks consistency, not authorship. Use a
separately trusted digest to check identity across a handoff. This is neither
a signature nor engineering qualification.

## Integration

Does not create a new authority or registry. Exposes structured JSON for consumption by existing Aether, SecondSelf and CHJ capability interfaces.
