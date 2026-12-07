"""
Core prompt building, validation, family generation, consistency and compatibility checks.
Deterministic package identities and reproducible prompt generation.
"""

from __future__ import annotations
import hashlib
import json
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from .integrity import seal_artifact, verify_artifact
from .library import (
    ORIGINAL_DESCRIPTORS,
    DEFAULT_DESCRIPTORS,
    BRANDING,
    load_vehicle_categories,
    load_component_library,
)

SCHEMA_VERSION = "2.1.0"


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_package_id(payload: Dict[str, Any], namespace: str = "eco-mobility") -> str:
    """Deterministic content-addressed identity for a design package or prompt set."""
    canonical = _canonical_json(payload)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return f"{namespace}-{SCHEMA_VERSION}-{digest}"


def get_base_prompt(category: str, variation: str) -> str:
    if not isinstance(category, str) or not category.strip():
        raise ValueError("category must be a nonempty string.")
    if not isinstance(variation, str) or not variation.strip():
        raise ValueError("variation must be a nonempty string.")
    cats = load_vehicle_categories()["categories"]
    if category not in cats:
        raise ValueError(f"Unknown category: {category}. Available: {list(cats.keys())}")
    for item in cats[category]:
        if item["name"].casefold() == variation.casefold():
            return item["prompt"]
    names = [i["name"] for i in cats[category]]
    raise ValueError(f"Unknown variation '{variation}' in {category}. Available: {names}")


_TEXT_FIELDS = ("controller", "finish", "notes", "seed")
_NUMERIC_LABEL_FIELDS = ("voltage", "capacity", "power")
_FLAG_FIELDS = ("multi_view", "exploded", "conceptual_only")
_SPEC_FIELDS = frozenset(("category", "variation", "descriptors", "components",
                         *_TEXT_FIELDS, *_NUMERIC_LABEL_FIELDS, *_FLAG_FIELDS))


def _resolve_spec(spec: Any) -> Tuple[str, List[str], List[Tuple[str, str]]]:
    """Resolve the exact inputs used by both validation and rendering."""
    if not isinstance(spec, dict):
        raise ValueError("Specification must be a JSON object.")
    unknown = [repr(key) for key in spec if key not in _SPEC_FIELDS]
    if unknown:
        raise ValueError("Unsupported specification fields: " + ", ".join(sorted(unknown)))
    base = get_base_prompt(spec.get("category"), spec.get("variation"))
    for key in _TEXT_FIELDS:
        value = spec.get(key)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{key} must be a string or null.")
    for key in _NUMERIC_LABEL_FIELDS:
        value = spec.get(key)
        if value is not None and not (isinstance(value, str) or type(value) is int
                                     or (type(value) is float and math.isfinite(value))):
            raise ValueError(f"{key} must be text, a finite number, or null.")
    for key in _FLAG_FIELDS:
        if key in spec and type(spec[key]) is not bool:
            raise ValueError(f"{key} must be a boolean.")
    if spec.get("conceptual_only", True) is not True:
        raise ValueError("conceptual_only must be true; engineering validation is not supported.")

    for key in ("descriptors", "components"):
        value = spec.get(key)
        if value is not None and not (isinstance(value, list)
                and all(isinstance(item, str) and bool(item.strip()) for item in value)):
            raise ValueError(f"{key} must be a list of nonempty strings or null.")
    supplied = spec.get("descriptors")
    descriptors = list(DEFAULT_DESCRIPTORS if supplied is None else supplied)
    for value in descriptors:
        if value not in ORIGINAL_DESCRIPTORS:
            raise ValueError(f"Unknown descriptor: {value!r}")
    if spec.get("multi_view") and "cameras" not in descriptors:
        descriptors.append("cameras")
    if spec.get("exploded") and "exploded" not in descriptors:
        descriptors.append("exploded")
    ordered = [key for key in ORIGINAL_DESCRIPTORS if key in descriptors]

    resolved = []
    if spec.get("components"):
        catalog = load_component_library()["components"]
        for key in spec["components"]:
            if key not in catalog:
                raise ValueError(f"Unknown component: {key!r}")
            resolved.append((key, catalog[key]["prompt_fragment"]))
    return base, ordered, resolved


def build_prompt(
    category: str,
    variation: str,
    voltage: Optional[str] = None,
    capacity: Optional[str] = None,
    power: Optional[str] = None,
    controller: Optional[str] = None,
    finish: Optional[str] = None,
    notes: Optional[str] = None,
    descriptors: Optional[List[str]] = None,
    components: Optional[List[str]] = None,
    multi_view: bool = False,
    exploded: bool = False,
    conceptual_only: bool = True,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build a complete, reproducible prompt.
    Same inputs always produce the same prompt text and package_id.
    """
    base, ordered, resolved = _resolve_spec(locals())

    extras = []
    if voltage:
        extras.append(f"{voltage}V")
    if capacity:
        extras.append(f"{capacity}Ah")
    if power:
        extras.append(f"{power} kW motor")
    if controller:
        extras.append(f"controller: {controller}")
    if finish:
        extras.append(f"finish: {finish}")
    extra_str = f" Additional specs: {', '.join(extras)}." if extras else ""

    note_str = f" Notes: {notes}." if notes else ""

    desc_str = "".join(ORIGINAL_DESCRIPTORS[key] for key in ordered)
    comp_str = "".join(" " + fragment for _, fragment in resolved)
    used_comps = [key for key, _ in resolved]

    full_prompt = f"{base}{extra_str}{note_str}{desc_str}{comp_str}".strip()

    id_payload = {
        "category": category,
        "variation": variation,
        "voltage": voltage,
        "capacity": capacity,
        "power": power,
        "controller": controller,
        "finish": finish,
        "notes": notes,
        "descriptors": ordered,
        "components": used_comps,
        "multi_view": multi_view,
        "exploded": exploded,
        "schema": SCHEMA_VERSION,
        "seed": seed,
    }
    package_id = compute_package_id(id_payload)

    warnings = [
        "CONCEPTUAL visualization only. Do not interpret any values as engineering-validated "
        "specifications, structural ratings, electrical ratings, or manufacturing tolerances."
    ]
    if extras:
        warnings.append("User-supplied quantitative specs are included as-is and are not validated by this tool.")

    return seal_artifact("design", {
        "conceptual_only": True,
        "prompt": full_prompt,
        "package_id": package_id,
        "schema_version": SCHEMA_VERSION,
        "category": category,
        "variation": variation,
        "descriptors_used": ordered,
        "components_used": used_comps,
        "specs": {
            "voltage": voltage,
            "capacity": capacity,
            "power": power,
            "controller": controller,
            "finish": finish,
        },
        "notes": notes,
        "branding": BRANDING,
        "warnings": warnings,
        "attribution": "Original DESCRIPTORS and structure from EcoMobilityLauncher/Eco-Mobility-prompts. Expanded material is conceptual.",
        "reproducible": True,
    })


def validate_spec(spec: Any) -> Dict[str, Any]:
    issues: List[str] = []
    warnings: List[str] = []
    recommendations: List[str] = []

    try:
        _resolve_spec(spec)
    except ValueError as exc:
        issues.append(str(exc))

    if isinstance(spec, dict):
        for f in ("voltage", "capacity", "power", "finish"):
            if not spec.get(f):
                recommendations.append(f"Consider providing '{f}' for a more complete prompt.")

        if not spec.get("controller"):
            warnings.append("Controller not specified — electronics packaging will remain generic.")

        if spec.get("exploded") and not spec.get("components"):
            warnings.append("Exploded view requested without explicit component list; default separation will be used.")

    warnings.append(
        "All outputs remain CONCEPTUAL. This tool never assigns structural ratings, continuous current limits, or manufacturing tolerances."
    )

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "recommendations": recommendations,
        "spec": spec,
    }


def check_component_compatibility(components: List[str]) -> Dict[str, Any]:
    known_compatible: List[Tuple[str, str]] = []
    unknown: List[str] = []
    missing: List[str] = []
    details: Dict[str, Any] = {}

    lib = load_component_library().get("components", {})
    for c in components:
        if c not in lib:
            missing.append(c)
            continue
        info = lib[c]
        details[c] = {
            "compatible_with": info.get("compatible_with", []),
            "unknown_or_unvalidated": info.get("unknown_or_unvalidated", []),
        }
        for other in components:
            if other == c:
                continue
            if other in info.get("compatible_with", []):
                pair = tuple(sorted([c, other]))
                if pair not in known_compatible:
                    known_compatible.append(pair)
            else:
                key = f"{c}<->{other}"
                if key not in unknown and f"{other}<->{c}" not in unknown:
                    unknown.append(key)

    return {
        "components": components,
        "known_compatible_pairs": [list(p) for p in known_compatible],
        "unvalidated_pairs": unknown,
        "missing_components": missing,
        "details": details,
        "note": "Known compatibility is from the public component library language only. Absence of a rating does not imply incompatibility; it means the relationship is unvalidated for engineering use.",
    }


def check_cross_view_consistency(
    base_result: Dict[str, Any],
    variant_results: List[Dict[str, Any]],
    variant_names: Optional[List[str]] = None,
) -> Dict[str, Any]:
    issues: List[str] = []
    notes: List[str] = []
    variant_names = variant_names or []

    base_cat = base_result.get("category")
    base_var = base_result.get("variation")
    base_finish = (base_result.get("specs") or {}).get("finish")
    base_comps = set(base_result.get("components_used") or [])
    base_specs = base_result.get("specs") or {}

    for i, v in enumerate(variant_results):
        name = variant_names[i] if i < len(variant_names) else ""
        is_colorway = "colorway" in name.lower()

        if v.get("category") != base_cat or v.get("variation") != base_var:
            issues.append(f"Variant {i} ({name}): category/variation mismatch with base.")

        vs = v.get("specs") or {}
        for key in ("voltage", "capacity", "power", "controller"):
            if base_specs.get(key) and vs.get(key) and base_specs.get(key) != vs.get(key):
                issues.append(
                    f"Variant {i} ({name}): {key} differs from base "
                    f"({base_specs.get(key)} vs {vs.get(key)})."
                )

        v_finish = vs.get("finish")
        if base_finish and v_finish and base_finish != v_finish and not is_colorway:
            issues.append(
                f"Variant {i} ({name}): finish differs from base without colorway intent "
                f"({base_finish} vs {v_finish})."
            )

        v_comps = set(v.get("components_used") or [])
        if base_comps and v_comps and not is_colorway:
            if not base_comps.issubset(v_comps) and not v_comps.issubset(base_comps):
                notes.append(f"Variant {i} ({name}): component set differs from base.")

        warns = v.get("warnings") or []
        if not any("CONCEPTUAL" in w for w in warns):
            issues.append(f"Variant {i} ({name}): missing mandatory CONCEPTUAL warning.")

    config_fp = {
        "category": base_cat,
        "variation": base_var,
        "voltage": base_specs.get("voltage"),
        "capacity": base_specs.get("capacity"),
        "power": base_specs.get("power"),
        "controller": base_specs.get("controller"),
    }

    return {
        "consistent": len(issues) == 0,
        "issues": issues,
        "notes": notes,
        "configuration_fingerprint": config_fp,
        "note": (
            "Consistency is linguistic and structural within the prompt set. "
            "It does not certify geometric or engineering consistency of any generated 3D asset. "
            "Colorway variants may differ in finish by design."
        ),
    }


def generate_family(
    category: str,
    variation: str,
    base_specs: Optional[Dict[str, Any]] = None,
    colorways: bool = True,
    views: bool = True,
    exploded: bool = True,
) -> Dict[str, Any]:
    base_specs = base_specs or {}
    variants = []

    core = build_prompt(
        category=category,
        variation=variation,
        voltage=base_specs.get("voltage"),
        capacity=base_specs.get("capacity"),
        power=base_specs.get("power"),
        controller=base_specs.get("controller"),
        finish=base_specs.get("finish"),
        notes=base_specs.get("notes"),
    )
    variants.append({"name": "core", "result": core})

    if colorways:
        for label, finish in [
            ("graphite_eco", "satin graphite + eco-green accent"),
            ("desert_khaki", "matte desert khaki + black hardware"),
            ("midnight_neon", "metallic midnight blue + neon green pinstripe"),
        ]:
            r = build_prompt(
                category=category,
                variation=variation,
                voltage=base_specs.get("voltage"),
                capacity=base_specs.get("capacity"),
                power=base_specs.get("power"),
                controller=base_specs.get("controller"),
                finish=finish,
                notes=base_specs.get("notes"),
                descriptors=["materials", "wiring", "textures", "lighting", "quality", "colorways"],
            )
            variants.append({"name": f"colorway_{label}", "result": r})

    if views:
        r = build_prompt(
            category=category,
            variation=variation,
            voltage=base_specs.get("voltage"),
            capacity=base_specs.get("capacity"),
            power=base_specs.get("power"),
            controller=base_specs.get("controller"),
            finish=base_specs.get("finish"),
            notes=base_specs.get("notes"),
            multi_view=True,
        )
        variants.append({"name": "multi_view", "result": r})

    if exploded:
        r = build_prompt(
            category=category,
            variation=variation,
            voltage=base_specs.get("voltage"),
            capacity=base_specs.get("capacity"),
            power=base_specs.get("power"),
            controller=base_specs.get("controller"),
            finish=base_specs.get("finish"),
            notes=base_specs.get("notes"),
            exploded=True,
            components=["battery_enclosure", "motor_mounting", "wiring_layout", "frame_geometry"],
        )
        variants.append({"name": "exploded_assembly", "result": r})

    variant_names = [v["name"] for v in variants]
    consistency = check_cross_view_consistency(
        core,
        [v["result"] for v in variants[1:]],
        variant_names=variant_names[1:],
    )
    family_payload = {
        "category": category,
        "variation": variation,
        "base_specs": {
            "voltage": base_specs.get("voltage"),
            "capacity": base_specs.get("capacity"),
            "power": base_specs.get("power"),
            "controller": base_specs.get("controller"),
        },
        "variant_names": variant_names,
        "schema": SCHEMA_VERSION,
    }
    family_id = compute_package_id(family_payload, namespace="eco-family")

    return seal_artifact("family", {
        "conceptual_only": True,
        "family_id": family_id,
        "schema_version": SCHEMA_VERSION,
        "category": category,
        "variation": variation,
        "base_specs": base_specs,
        "variants": variants,
        "consistency": consistency,
        "attribution": "Original descriptors preserved from EcoMobilityLauncher. Conceptual product family visualization.",
        "warnings": [
            "CONCEPTUAL visualization family only. Do not interpret any values as engineering-validated "
            "specifications, structural ratings, electrical ratings, or manufacturing tolerances."
        ],
        "reproducible": True,
    })


def export_package(
    items: List[Dict[str, Any]],
    package_name: str = "eco-mobility-design-package",
    applications: Optional[List[str]] = None,
) -> Dict[str, Any]:
    applications = applications or [
        "product-family-development",
        "modular-component-libraries",
        "preliminary-bills-of-materials",
        "assembly-and-service-documentation",
        "product-catalogs",
        "commercial-presentation-packages",
        "reusable-design-mechanisms-for-CHJ-SAM",
    ]

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Export item {index} must be a JSON object.")
        # Legacy unsealed entries can be preserved. If a receipt is supplied,
        # do not silently wrap stale or altered child content in a new digest.
        if "artifact_integrity" in item and not verify_artifact(item):
            raise ValueError(f"Export item {index} has invalid artifact integrity.")

    id_payload = {
        "name": package_name,
        "item_ids": [i.get("package_id") for i in items],
        "schema": SCHEMA_VERSION,
    }
    package_id = compute_package_id(id_payload, namespace="eco-package")

    return seal_artifact("export", {
        "conceptual_only": True,
        "package_id": package_id,
        "package_name": package_name,
        "schema_version": SCHEMA_VERSION,
        "branding": BRANDING,
        "attribution": {
            "original_repo": "EcoMobilityLauncher/Eco-Mobility-prompts",
            "note": "Conceptual visualization package. No engineering validation implied.",
        },
        "applications": applications,
        "items": items,
        "integration": {
            "aether": "Consume structured items via existing capability interface; map category/variation to design nodes.",
            "secondself": "Use prompt text + metadata for generative design sessions; retain conceptual_only flag.",
            "chj_sam": "Register only qualified public design mechanisms for retrieval. Do not create a new authority or registry. Preserve conceptual vs validated distinction.",
            "meshy_adapter": "Optional — see adapters/meshy.py for prompt formatting helpers.",
        },
        "reproducible": True,
    })
