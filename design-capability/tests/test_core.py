#!/usr/bin/env python3
"""Regression tests — run offline from a clean install."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eco_mobility import (
    build_prompt,
    validate_spec,
    generate_family,
    export_package,
    compute_package_id,
    check_component_compatibility,
    check_cross_view_consistency,
    ORIGINAL_DESCRIPTORS,
    __version__,
)


def test_version():
    assert __version__ == "2.1.0"


def test_original_descriptors_intact():
    assert "powder-coated steel" in ORIGINAL_DESCRIPTORS["materials"]
    assert "HV orange conduits" in ORIGINAL_DESCRIPTORS["wiring"]
    assert "cyclorama studio" in ORIGINAL_DESCRIPTORS["lighting"]
    assert len(ORIGINAL_DESCRIPTORS) == 8


def test_reproducible_package_id():
    a = build_prompt("Electric Bicycles", "Urban Commuter", voltage="48", capacity="14")
    b = build_prompt("Electric Bicycles", "Urban Commuter", voltage="48", capacity="14")
    assert a["package_id"] == b["package_id"]
    assert a["prompt"] == b["prompt"]
    assert a["reproducible"] is True


def test_different_specs_different_id():
    a = build_prompt("Electric Bicycles", "Urban Commuter", voltage="48")
    b = build_prompt("Electric Bicycles", "Urban Commuter", voltage="72")
    assert a["package_id"] != b["package_id"]


def test_multiple_vehicle_types():
    designs = [
        ("Electric Bicycles", "Urban Commuter"),
        ("Recumbent and Reverse Trikes", "Reverse Trike / Spyder Style"),
        ("Enclosed Micro-EVs and Velomobiles", "Velomobile"),
        ("Adaptive Mobility Vehicles", "Adaptive Handcycle / Trike"),
        ("Cargo Bikes and Trikes", "Front-Loader Cargo Trike"),
        ("Solar-Assisted Vehicles and Trailers", "Solar Trailer or Range Extender"),
    ]
    for cat, var in designs:
        r = build_prompt(cat, var, multi_view=True)
        assert "Photorealistic" in r["prompt"] or "photorealistic" in r["prompt"].lower()
        assert "CONCEPTUAL" in r["warnings"][0]
        assert r["package_id"].startswith("eco-mobility-")


def test_component_compatibility():
    res = check_component_compatibility(["battery_enclosure", "motor_mounting", "wiring_layout"])
    assert "battery_enclosure" in res["details"]
    assert len(res["known_compatible_pairs"]) >= 1
    assert "note" in res


def test_family_and_consistency():
    family = generate_family(
        "Cargo Bikes and Trikes",
        "Front-Loader Cargo Trike",
        {"voltage": "48", "capacity": "30", "power": "1.5", "finish": "satin graphite"},
    )
    assert family["family_id"].startswith("eco-family-")
    assert len(family["variants"]) >= 4
    assert family["consistency"]["consistent"] is True
    assert family["consistency"]["issues"] == []
    assert any("CONCEPTUAL" in w for w in family.get("warnings", []))
    family2 = generate_family(
        "Cargo Bikes and Trikes",
        "Front-Loader Cargo Trike",
        {"voltage": "48", "capacity": "30", "power": "1.5", "finish": "satin graphite"},
    )
    assert family["family_id"] == family2["family_id"]


def test_export_package():
    items = [
        build_prompt("Electric Bicycles", "Urban Commuter", voltage="48"),
        build_prompt("Modular Battery and Drivetrain Systems", "Modular Battery Pack"),
    ]
    pkg = export_package(items, package_name="test-pkg")
    assert pkg["package_id"].startswith("eco-package-")
    assert "product-family-development" in pkg["applications"]
    assert "chj_sam" in pkg["integration"]


def test_validate():
    v = validate_spec({"category": "Electric Bicycles", "variation": "Urban Commuter"})
    assert v["valid"] is True
    bad = validate_spec({"category": "NoSuch", "variation": "X"})
    assert bad["valid"] is False


def run_all():
    tests = [
        test_version,
        test_original_descriptors_intact,
        test_reproducible_package_id,
        test_different_specs_different_id,
        test_multiple_vehicle_types,
        test_component_compatibility,
        test_family_and_consistency,
        test_export_package,
        test_validate,
    ]
    passed = 0
    failed = 0
    results = []
    for t in tests:
        try:
            t()
            passed += 1
            results.append(f"PASS {t.__name__}")
            print(f"PASS {t.__name__}")
        except Exception as e:
            failed += 1
            results.append(f"FAIL {t.__name__}: {e}")
            print(f"FAIL {t.__name__}: {e}")
    print(f"\n{passed} passed, {failed} failed")
    return passed, failed, results


if __name__ == "__main__":
    p, f, _ = run_all()
    sys.exit(0 if f == 0 else 1)
