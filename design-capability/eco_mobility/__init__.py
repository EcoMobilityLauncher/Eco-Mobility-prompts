"""
Eco Mobility Product Design Capability
Standalone, provider-agnostic, conceptual visualization toolkit.

Original descriptors and branding preserved from EcoMobilityLauncher/Eco-Mobility-prompts.
All outputs are conceptual only — never invent structural, electrical or manufacturing ratings.
"""

__version__ = "2.1.0"
__attribution__ = "Original DESCRIPTORS, branding and prompt structure from EcoMobilityLauncher/Eco-Mobility-prompts"

from .core import (
    build_prompt,
    validate_spec,
    generate_family,
    export_package,
    compute_package_id,
    check_cross_view_consistency,
    check_component_compatibility,
)
from .integrity import verify_artifact
from .library import load_vehicle_categories, load_component_library, ORIGINAL_DESCRIPTORS, BRANDING

__all__ = [
    "build_prompt",
    "validate_spec",
    "verify_artifact",
    "generate_family",
    "export_package",
    "compute_package_id",
    "check_cross_view_consistency",
    "check_component_compatibility",
    "load_vehicle_categories",
    "load_component_library",
    "ORIGINAL_DESCRIPTORS",
    "BRANDING",
    "__version__",
]
