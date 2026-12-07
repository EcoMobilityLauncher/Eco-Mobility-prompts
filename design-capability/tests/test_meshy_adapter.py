"""Regression tests for the public offline formatting adapter."""
from eco_mobility.adapters.meshy import format_batch_for_meshy, format_for_meshy


def test_package_adapter_preserves_identity_and_attribution():
    attribution = {"source": "local fixture"}
    design = {
        "prompt": "conceptual cargo trike",
        "package_id": "fixture-package",
        "attribution": attribution,
        "warnings": ["Concept only"],
    }
    result = format_for_meshy(design, ["isometric"])
    assert result["provider"] == "meshy"
    assert result["prompt"] == "conceptual cargo trike isometric"
    assert result["package_id"] == "fixture-package"
    assert result["attribution"] == attribution
    assert result["warnings"] == ["Concept only"]
    assert design["prompt"] == "conceptual cargo trike"


def test_batch_preserves_variant_order_and_has_no_side_effects():
    family = {"variants": [{"result": {"package_id": "two"}}, {"result": {"package_id": "one"}}]}
    assert [p["package_id"] for p in format_batch_for_meshy(family)] == ["two", "one"]
    assert format_batch_for_meshy({}) == []
