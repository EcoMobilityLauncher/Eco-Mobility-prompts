#!/usr/bin/env python3
"""
Standalone CLI for Eco Mobility Product Design Capability.
Operates fully offline. No Grok, no internet, no paid model calls required.
"""

from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from . import (
    __version__,
    build_prompt,
    validate_spec,
    verify_artifact,
    generate_family,
    export_package,
    check_component_compatibility,
    check_cross_view_consistency,
    load_vehicle_categories,
    load_component_library,
)
from .integrity import KINDS


def cmd_list_categories(_args):
    cats = load_vehicle_categories()["categories"]
    for c, items in cats.items():
        print(c)
        for it in items:
            print(f"  - {it['name']}")


def cmd_list_components(_args):
    lib = load_component_library()["components"]
    for cid, info in lib.items():
        print(f"{cid}: {info['description']}")


def cmd_build(args):
    descs = [d.strip() for d in args.descriptors.split(",")] if args.descriptors is not None else None
    comps = [c.strip() for c in args.components.split(",")] if args.components is not None else None
    try:
        result = build_prompt(
            category=args.category,
            variation=args.variation,
            voltage=args.voltage,
            capacity=args.capacity,
            power=args.power,
            controller=args.controller,
            finish=args.finish,
            notes=args.notes,
            descriptors=descs,
            components=comps,
            multi_view=args.multi_view,
            exploded=args.exploded,
        )
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(result["prompt"])
        print(f"\npackage_id: {result['package_id']}")
        for w in result.get("warnings", []):
            print(f"WARNING: {w}")
    if not any("CONCEPTUAL" in w for w in result.get("warnings", [])):
        print("WARNING: CONCEPTUAL visualization only.", file=sys.stderr)


def _reject_nonfinite(token):
    raise ValueError(f"{token} is not a JSON number.")


def _reject_duplicate_keys(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f"Duplicate JSON object key: {key!r}")
        record[key] = value
    return record


def cmd_verify(args):
    try:
        value = json.loads(Path(args.file).read_text(encoding="utf-8"),
                           parse_constant=_reject_nonfinite,
                           object_pairs_hook=_reject_duplicate_keys)
        valid = verify_artifact(value, expected_digest=args.expected_digest,
                                expected_kind=args.kind)
        result = {"valid": valid}
        if not valid:
            result["error"] = "Artifact integrity, kind, or expected digest did not match."
    except (OSError, ValueError, RecursionError) as exc:
        result = {"valid": False, "error": str(exc)}
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 2


def cmd_validate(args):
    try:
        raw = Path(args.file).read_text(encoding="utf-8") if args.file is not None else args.spec
        spec = json.loads(raw, parse_constant=_reject_nonfinite)
    except (OSError, ValueError) as exc:
        print(json.dumps({"valid": False, "issues": [f"Cannot read specification: {exc}"]}, indent=2))
        return 2
    result = validate_spec(spec)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 2


def cmd_family(args):
    specs = {
        "voltage": args.voltage,
        "capacity": args.capacity,
        "power": args.power,
        "controller": args.controller,
        "finish": args.finish,
        "notes": args.notes,
    }
    try:
        family = generate_family(args.category, args.variation, specs)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
    text = json.dumps(family, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {args.output}  family_id={family['family_id']}")
    else:
        print(text)
    if not family.get("consistency", {}).get("consistent", True):
        print("error: family configuration consistency check failed", file=sys.stderr)
        for issue in family.get("consistency", {}).get("issues", []):
            print(f"  - {issue}", file=sys.stderr)
        sys.exit(3)


def cmd_compat(args):
    comps = [c.strip() for c in args.components.split(",")]
    print(json.dumps(check_component_compatibility(comps), indent=2))


def cmd_export(args):
    if not args.name or Path(args.name).name != args.name or args.name in {".", ".."}:
        raise ValueError("Package name must be a single filename stem.")
    specs = json.loads(Path(args.specs_file).read_text(encoding="utf-8"),
                       parse_constant=_reject_nonfinite)
    if not isinstance(specs, list) or not specs:
        raise ValueError("Export specifications must be a nonempty JSON array.")
    items = []
    for index, spec in enumerate(specs, start=1):
        if not isinstance(spec, dict):
            raise ValueError(f"Export specification {index}: expected a JSON object.")
        try:
            items.append(build_prompt(**spec))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Export specification {index}: {exc}") from exc
    package = export_package(items, package_name=args.name)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    jpath = outdir / f"{args.name}.json"
    jpath.write_text(json.dumps(package, indent=2), encoding="utf-8")
    print(f"Wrote {jpath}  package_id={package['package_id']}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="eco-mobility",
        description=f"Eco Mobility Product Design Capability v{__version__} (offline, conceptual only)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list-categories")
    p.set_defaults(func=cmd_list_categories)

    p = sub.add_parser("list-components")
    p.set_defaults(func=cmd_list_components)

    p = sub.add_parser("build")
    p.add_argument("--category", required=True)
    p.add_argument("--variation", required=True)
    p.add_argument("--voltage")
    p.add_argument("--capacity")
    p.add_argument("--power")
    p.add_argument("--controller")
    p.add_argument("--finish")
    p.add_argument("--notes")
    p.add_argument("--descriptors", help="comma-separated")
    p.add_argument("--components", help="comma-separated")
    p.add_argument("--multi-view", action="store_true")
    p.add_argument("--exploded", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("validate")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--spec", help="JSON string")
    source.add_argument("--file", help="path to JSON file")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("verify", help="verify an artifact digest without invoking a provider")
    p.add_argument("--file", required=True, help="path to a built artifact JSON file")
    p.add_argument("--expected-digest", help="separately recorded sha256:<64 lowercase hex>")
    p.add_argument("--kind", choices=KINDS)
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("family")
    p.add_argument("--category", required=True)
    p.add_argument("--variation", required=True)
    p.add_argument("--voltage")
    p.add_argument("--capacity")
    p.add_argument("--power")
    p.add_argument("--controller")
    p.add_argument("--finish")
    p.add_argument("--notes")
    p.add_argument("--output")
    p.set_defaults(func=cmd_family)

    p = sub.add_parser("compat")
    p.add_argument("--components", required=True, help="comma-separated component ids")
    p.set_defaults(func=cmd_compat)

    p = sub.add_parser("export")
    p.add_argument("--specs-file", required=True)
    p.add_argument("--name", default="eco-mobility-design-package")
    p.add_argument("--outdir", default=".")
    p.set_defaults(func=cmd_export)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
