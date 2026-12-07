# Source locations

## Public-safe modules

The complete offline package (including `eco_mobility/core.py`, `library.py`, `cli.py`, data, tests) is distributed as:

- `eco-mobility-2.1.0-public.tar.gz` on the private ECO_MOBILITY_STACK Google Drive folder
- SHA256 published alongside the archive

This keeps the public git history lean while ensuring a reproducible offline install.

## Defect repairs (v2.1.0)

1. **Configuration consistency** — Colorway variants no longer fail consistency; electrical specs must match across the family; intentional finish changes are allowed only for colorway variants.
2. **Mandatory CONCEPTUAL warnings** — Present on every prompt result and on family exports.
3. **Package identity** — Content-addressed `package_id` / `family_id` are deterministic for identical inputs.
4. **CLI exit codes** — `0` success; `2` validation/usage error (clean message, no traceback); `3` consistency failure.

## Geometry lock

`eco_mobility/data/geometry-references.json` defines `geo-cargo-trike-v1` for the Modular Electric Cargo Trike so subsequent renders do not randomly redesign the vehicle.

## Regression

9/9 tests PASS from clean extraction of the public tarball.
