"""
Canonical libraries: original descriptors (verbatim) + expanded public component library.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List

PACKAGE_ROOT = Path(__file__).resolve().parent
DATA_DIR = PACKAGE_ROOT / "data"

# Exact original strings from EcoMobilityLauncher App.js — DO NOT ALTER
ORIGINAL_DESCRIPTORS: Dict[str, str] = {
    "materials": " Realistic materials: powder-coated steel, bead-blasted aluminum, satin ABS plastics, matte polycarbonate lenses, synthetic leather, braided cables. Visible stainless cap screws, nyloc nuts, rivnuts, dzus fasteners where appropriate.",
    "wiring": " Show HV orange conduits, braided phase leads, Deutsch/XT90/Anderson connectors with silicone boots, cable clamps and grommets. Add safety decals, QR service labels, embossed branding.",
    "textures": " Subtle manufacturing marks: light scratches, brushed grain, extrusion seams, TIG weld coloring, faint road dust in crevices.",
    "lighting": " Clean white cyclorama studio, soft three-point lighting, mild floor reflection, HDR highlights, controlled shadow falloff.",
    "cameras": " Primary 3/4 front-left view; also provide top-down, side profile, rear 3/4, and a macro detail of powertrain/battery/controls.",
    "exploded": " Include an exploded-view variant separating body panels, battery tray, motor, controllers, suspension, and fasteners along aligned axes with clear spacing.",
    "colorways": " Colorways: (1) satin graphite + eco-green accent, (2) matte desert khaki + black hardware, (3) metallic midnight blue + neon green pinstripe.",
    "quality": " Photorealistic, clean topology, watertight geometry, high-detail normals; avoid stylization; prioritize manufacturable realism.",
}

DEFAULT_DESCRIPTORS = ["materials", "wiring", "textures", "lighting", "quality"]

BRANDING = {
    "brandColor": "#0ea5e9",
    "accentColor": "#22c55e",
    "tone": "clean, technical, eco-forward, professional product photography",
}

# Public-safe component library (visualization language only)
PUBLIC_COMPONENT_LIBRARY: Dict[str, Any] = {
    "meta": {
        "version": "2.1.0",
        "scope": "public conceptual visualization",
        "note": "No structural ratings, electrical ratings or manufacturing tolerances are claimed or invented.",
    },
    "components": {
        "battery_enclosure": {
            "id": "battery_enclosure",
            "description": "Battery enclosure and mounting tray",
            "prompt_fragment": "Clear battery enclosure or tray with accessible mounting points, service covers, and logical cable exit paths. Conceptual thermal and structural packaging only.",
            "tags": ["power", "serviceable"],
            "compatible_with": ["motor_mounting", "wiring_layout", "frame_geometry", "modular_interfaces"],
            "unknown_or_unvalidated": ["specific IP ratings", "thermal limits", "crash structure"],
        },
        "motor_mounting": {
            "id": "motor_mounting",
            "description": "Motor mounting interfaces",
            "prompt_fragment": "Motor mounting interfaces shown with realistic fasteners and alignment features. Mid-drive, hub, or custom placement as specified. Conceptual only.",
            "tags": ["drivetrain"],
            "compatible_with": ["battery_enclosure", "wiring_layout", "frame_geometry", "suspension"],
            "unknown_or_unvalidated": ["continuous torque ratings", "mounting load capacity"],
        },
        "wiring_layout": {
            "id": "wiring_layout",
            "description": "HV and control wiring",
            "prompt_fragment": "Show HV orange conduits, braided phase leads, Deutsch/XT90/Anderson connectors with silicone boots, cable clamps and grommets. Add safety decals, QR service labels, embossed branding.",
            "tags": ["electrical", "safety"],
            "compatible_with": ["battery_enclosure", "motor_mounting", "controller_integration"],
            "unknown_or_unvalidated": ["wire gauge", "fuse ratings", "EMI performance"],
        },
        "controller_integration": {
            "id": "controller_integration",
            "description": "Controller and electronics packaging",
            "prompt_fragment": "Controller and electronics packaged with realistic heat-sink or enclosure forms, clear connector orientation, and service access. Conceptual only.",
            "tags": ["electrical"],
            "compatible_with": ["wiring_layout", "battery_enclosure", "motor_mounting"],
            "unknown_or_unvalidated": ["current limits", "thermal derating"],
        },
        "frame_geometry": {
            "id": "frame_geometry",
            "description": "Frame tubes or monocoque structure",
            "prompt_fragment": "Frame tubes or monocoque with realistic joints, welds or bonded seams, mounting bosses and reinforcement conceptually indicated.",
            "tags": ["structure"],
            "compatible_with": ["suspension", "steering", "motor_mounting", "battery_enclosure", "modular_interfaces"],
            "unknown_or_unvalidated": ["yield strength", "fatigue life", "wall thickness"],
        },
        "suspension": {
            "id": "suspension",
            "description": "Suspension configuration",
            "prompt_fragment": "Suspension elements (forks, shocks, linkages) with realistic travel indication and mounting geometry. Conceptual layout only.",
            "tags": ["chassis"],
            "compatible_with": ["frame_geometry", "steering", "braking"],
            "unknown_or_unvalidated": ["spring rates", "damping curves", "travel limits"],
        },
        "steering": {
            "id": "steering",
            "description": "Steering and controls",
            "prompt_fragment": "Steering geometry, handlebars or tiller, control pods and displays integrated cleanly. Conceptual kinematics only.",
            "tags": ["controls"],
            "compatible_with": ["frame_geometry", "suspension", "braking"],
            "unknown_or_unvalidated": ["steering ratio", "lock-to-lock"],
        },
        "braking": {
            "id": "braking",
            "description": "Braking system",
            "prompt_fragment": "Brake calipers, discs or drums, lever or pedal interfaces, cable or hydraulic lines routed realistically. Conceptual only.",
            "tags": ["safety", "chassis"],
            "compatible_with": ["frame_geometry", "suspension", "steering"],
            "unknown_or_unvalidated": ["brake force", "rotor size ratings"],
        },
        "modular_interfaces": {
            "id": "modular_interfaces",
            "description": "Modular interchangeability interfaces",
            "prompt_fragment": "Standardized modular interfaces and quick-connect or bolted joints that visually support component interchangeability. Conceptual design language only.",
            "tags": ["modular"],
            "compatible_with": ["battery_enclosure", "motor_mounting", "frame_geometry"],
            "unknown_or_unvalidated": ["interface load ratings", "cycle life"],
        },
        "solar_array": {
            "id": "solar_array",
            "description": "Solar panel or array integration",
            "prompt_fragment": "Solar panel or array surfaces integrated with clean mounting, wiring paths and conceptual power contribution indication. Visualization only.",
            "tags": ["energy"],
            "compatible_with": ["battery_enclosure", "wiring_layout", "frame_geometry"],
            "unknown_or_unvalidated": ["panel wattage", "MPPT performance"],
        },
        "cargo_structure": {
            "id": "cargo_structure",
            "description": "Cargo box, platform or rack",
            "prompt_fragment": "Cargo box, platform or rack with realistic load surfaces, tie-down points and attachment to the primary structure. Conceptual only.",
            "tags": ["utility"],
            "compatible_with": ["frame_geometry", "modular_interfaces"],
            "unknown_or_unvalidated": ["payload rating", "CG limits"],
        },
        "accessibility_features": {
            "id": "accessibility_features",
            "description": "Adaptive / accessibility features",
            "prompt_fragment": "Accessible seating, transfer points, adaptive controls or wheelchair accommodation shown with clear ergonomics. Conceptual only.",
            "tags": ["adaptive"],
            "compatible_with": ["frame_geometry", "steering", "braking"],
            "unknown_or_unvalidated": ["regulatory compliance claims"],
        },
    },
}


def _read_catalog(filename: str, key: str) -> Dict[str, Any]:
    path = DATA_DIR / filename
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot load {filename}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get(key), dict) or not data[key]:
        raise ValueError(f"Invalid {filename}: expected a nonempty {key} object.")
    return data


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load_vehicle_categories() -> Dict[str, Any]:
    data = _read_catalog("vehicle-categories.json", "categories")
    for category, variants in data["categories"].items():
        if not _text(category) or not isinstance(variants, list) or not variants:
            raise ValueError(f"Invalid vehicle-categories.json category: {category!r}")
        seen = set()
        for variant in variants:
            if not isinstance(variant, dict) or not _text(variant.get("name")) or not _text(variant.get("prompt")):
                raise ValueError(f"Invalid vehicle-categories.json variation in {category!r}.")
            name = variant["name"].casefold()
            if name in seen:
                raise ValueError(f"Duplicate vehicle-categories.json variation in {category!r}: {variant['name']!r}")
            seen.add(name)
    return data


def load_component_library() -> Dict[str, Any]:
    data = _read_catalog("component-library.json", "components")
    for key, component in data["components"].items():
        if (not _text(key) or not isinstance(component, dict)
                or not _text(component.get("prompt_fragment")) or not _text(component.get("description"))):
            raise ValueError(f"Invalid component-library.json entry: {key!r}")
    return data


def get_component(comp_id: str) -> Dict[str, Any] | None:
    return load_component_library()["components"].get(comp_id)
