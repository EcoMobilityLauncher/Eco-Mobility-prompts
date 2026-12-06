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
- Optional Meshy formatting adapter (offline)
- Export packages for catalogs, preliminary BOMs (conceptual), assembly/service docs, commercial presentations, and CHJ/SAM mechanism reuse via existing interfaces

## Integration

Does not create a new authority or registry. Exposes structured JSON for consumption by existing Aether, SecondSelf and CHJ capability interfaces.
