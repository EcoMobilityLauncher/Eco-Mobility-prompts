"""Offline regression controls for the shared build and validation contract."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from eco_mobility import build_prompt, export_package, generate_family, validate_spec
from eco_mobility import library


ROOT = Path(__file__).resolve().parents[1]
VALID = {"category": "Electric Bicycles", "variation": "Urban Commuter"}


class DesignGateTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "eco_mobility.cli", *args],
                              cwd=ROOT, capture_output=True, text=True, check=False)

    def validate(self, value):
        return self.cli("validate", "--spec", json.dumps(value))

    def test_invalid_validation_exits_nonzero(self):
        result = self.validate(dict(VALID, variation="no such variation"))
        self.assertEqual(result.returncode, 2)
        self.assertFalse(json.loads(result.stdout)["valid"])

    def test_input_is_required_and_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            spec = Path(temp) / "spec.json"
            spec.write_text(json.dumps(VALID), encoding="utf-8")
            both = self.cli("validate", "--file", str(spec), "--spec", "{}")
            self.assertEqual(both.returncode, 2)
            self.assertIn("not allowed with", both.stderr)
            self.assertEqual(self.cli("validate", "--file", str(spec)).returncode, 0)
        none = self.cli("validate")
        self.assertEqual(none.returncode, 2)
        self.assertNotIn("Traceback", none.stderr)

    def test_malformed_or_unreadable_input_has_json_error(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing.json"
            bad_inputs = [
                ("--spec", "{"),
                ("--file", str(missing)),
                ("--spec", '{"category":NaN}'),
            ]
            for args in bad_inputs:
                with self.subTest(args=args):
                    result = self.cli("validate", *args)
                    self.assertEqual(result.returncode, 2)
                    self.assertFalse(json.loads(result.stdout)["valid"])
                    self.assertNotIn("Traceback", result.stderr)

    def test_build_and_validate_agree_for_case_and_real_catalog(self):
        mixed = dict(VALID, variation="uRbAn cOMMUTER")
        self.assertEqual(self.validate(mixed).returncode, 0)
        built = self.cli("build", "--category", mixed["category"], "--variation",
                         mixed["variation"], "--json")
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertEqual(json.loads(built.stdout)["prompt"], build_prompt(**VALID)["prompt"])
        for category, variants in library.load_vehicle_categories()["categories"].items():
            for variant in variants:
                spec = dict(category=category, variation=variant["name"].swapcase())
                with self.subTest(category=category, variant=variant["name"]):
                    self.assertTrue(validate_spec(spec)["valid"])
                    self.assertTrue(build_prompt(**spec)["prompt"])

    def test_unsupported_components_descriptors_and_flags_are_not_silenced(self):
        trials = [
            {"components": ["not-a-component"]},
            {"descriptors": ["not-a-descriptor"]},
            {"descriptors": "materials"},
            {"components": [None]},
            {"multi_view": "true"},
            {"conceptual_only": False},
            {"voltage": True},
        ]
        for args in trials:
            with self.subTest(args=args):
                self.assertFalse(validate_spec(dict(VALID, **args))["valid"])
                with self.assertRaises(ValueError):
                    build_prompt(**VALID, **args)
        self.assertIn("CONCEPTUAL", build_prompt(**VALID)["warnings"][0])

    def test_corrupt_and_missing_catalogs_cannot_pass_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            catalogs = Path(temp) / "data"
            shutil.copytree(library.DATA_DIR, catalogs)
            vehicle_catalog = catalogs / "vehicle-categories.json"
            component_catalog = catalogs / "component-library.json"
            with patch.object(library, "DATA_DIR", catalogs):
                vehicle_catalog.unlink()
                self.assertFalse(validate_spec(VALID)["valid"])
                with self.assertRaisesRegex(ValueError, "vehicle-categories.json"):
                    build_prompt(**VALID)
                shutil.copy(library.PACKAGE_ROOT / "data" / vehicle_catalog.name, vehicle_catalog)
                component_catalog.write_text('{"components":{"battery_enclosure":{}}}', encoding="utf-8")
                spec = dict(VALID, components=["battery_enclosure"])
                self.assertFalse(validate_spec(spec)["valid"])
                with self.assertRaisesRegex(ValueError, "component-library.json"):
                    build_prompt(**spec)

    def test_export_checks_all_items_before_writing_any_output(self):
        with tempfile.TemporaryDirectory() as temp:
            specfile = Path(temp) / "specs.json"
            dest = Path(temp) / "out"
            specfile.write_text(json.dumps([VALID, dict(VALID, components=["nope"])]),
                                encoding="utf-8")
            result = self.cli("export", "--specs-file", str(specfile), "--outdir", str(dest))
            self.assertEqual(result.returncode, 2)
            self.assertIn("Export specification 2", result.stderr)
            self.assertFalse(dest.exists())
            specfile.write_text(json.dumps([VALID]), encoding="utf-8")
            result = self.cli("export", "--specs-file", str(specfile), "--outdir", str(dest))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((dest / "eco-mobility-design-package.json").is_file())

    def test_previous_valid_identity_vectors_are_preserved(self):
        design = build_prompt(**VALID, voltage="48", capacity="14")
        family = generate_family(
            "Cargo Bikes and Trikes", "Front-Loader Cargo Trike",
            {"voltage": "48", "capacity": "30", "power": "1.5", "finish": "satin graphite"},
        )
        package = export_package([design], package_name="unchanged-baseline")
        self.assertEqual(design["package_id"], "eco-mobility-2.1.0-66743781b2897438")
        self.assertEqual(family["family_id"], "eco-family-2.1.0-5f79b152929d4f60")
        self.assertEqual(package["package_id"], "eco-package-2.1.0-30151b8951307f86")
