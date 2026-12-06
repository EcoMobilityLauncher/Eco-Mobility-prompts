"""Real artifacts, stable legacy IDs, round-trip and mutation controls."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import eco_mobility as eco
from eco_mobility import library


ROOT = Path(__file__).resolve().parents[1]
CATEGORY = "Electric Bicycles"
VARIATION = "Urban Commuter"


class ArtifactIntegrityTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "eco_mobility.cli", *args],
                              cwd=ROOT, capture_output=True, text=True, check=False)

    def test_design_id_stays_stable_while_branding_and_prompt_are_bound(self):
        design = eco.build_prompt(CATEGORY, VARIATION, voltage="48", capacity="14")
        with patch.dict(library.BRANDING, {"brandColor": "#123456"}):
            changed_brand = eco.build_prompt(CATEGORY, VARIATION, voltage="48", capacity="14")
        catalog = library.load_vehicle_categories()
        catalog["categories"][CATEGORY][0]["prompt"] += " Alternate reference."
        with patch("eco_mobility.core.load_vehicle_categories", return_value=catalog):
            changed_prompt = eco.build_prompt(CATEGORY, VARIATION, voltage="48", capacity="14")
        self.assertEqual(design["package_id"], "eco-mobility-2.1.0-66743781b2897438")
        self.assertEqual(changed_brand["package_id"], design["package_id"])
        self.assertEqual(changed_prompt["package_id"], design["package_id"])
        self.assertNotEqual(changed_prompt["prompt"], design["prompt"])
        self.assertNotEqual(design["branding"], changed_brand["branding"])
        self.assertNotEqual(design.get("artifact_integrity"), changed_brand.get("artifact_integrity"))
        self.assertNotEqual(design.get("artifact_integrity"), changed_prompt.get("artifact_integrity"))

    def test_family_notes_and_package_applications_change_digest_not_legacy_id(self):
        family = eco.generate_family(CATEGORY, VARIATION, {"notes": "original"})
        changed_family = eco.generate_family(CATEGORY, VARIATION, {"notes": "changed"})
        item = eco.build_prompt(CATEGORY, VARIATION)
        package = eco.export_package([item], applications=["catalog"])
        changed_package = eco.export_package([item], applications=["service"])
        self.assertEqual(family["family_id"], changed_family["family_id"])
        self.assertEqual(package["package_id"], changed_package["package_id"])
        self.assertNotEqual(family.get("artifact_integrity"), changed_family.get("artifact_integrity"))
        self.assertNotEqual(package.get("artifact_integrity"), changed_package.get("artifact_integrity"))

    def test_hash_matches_documented_payload_and_all_kinds_round_trip(self):
        d = eco.build_prompt(CATEGORY, VARIATION, notes="Café")
        f = eco.generate_family(CATEGORY, VARIATION)
        e = eco.export_package([d])
        for kind, artifact in (("design", d), ("family", f), ("export", e)):
            with self.subTest(kind=kind):
                payload = {k: v for k, v in artifact.items() if k != "artifact_integrity"}
                self.assertIs(payload["conceptual_only"], True)
                wire = json.dumps({"schema": "eco-mobility-artifact.v1", "kind": kind,
                                   "payload": payload}, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=False).encode("utf-8")
                expected = "sha256:" + hashlib.sha256(wire).hexdigest()
                self.assertEqual(artifact["artifact_integrity"]["digest"], expected)
                reloaded = json.loads(json.dumps(artifact, sort_keys=True, indent=2))
                self.assertTrue(eco.verify_artifact(reloaded, expected_digest=expected,
                                                    expected_kind=kind))
                self.assertFalse(eco.verify_artifact(reloaded, expected_digest="sha256:" + "0" * 64))

    def test_nested_and_top_level_changes_fail_before_reexport(self):
        design = eco.build_prompt(CATEGORY, VARIATION)
        family = eco.generate_family(CATEGORY, VARIATION)
        pkg = eco.export_package([design])
        family["variants"][0]["result"]["prompt"] += " Different design."
        pkg["items"][0]["specs"]["finish"] = "different"
        self.assertFalse(eco.verify_artifact(family))
        self.assertFalse(eco.verify_artifact(pkg))
        self.assertTrue(eco.verify_artifact(design))
        design["conceptual_only"] = False
        self.assertFalse(eco.verify_artifact(design))
        with self.assertRaisesRegex(ValueError, "invalid artifact integrity"):
            eco.export_package([design])

    def test_outputs_do_not_share_branding_or_input_aliases(self):
        left = eco.build_prompt(CATEGORY, VARIATION)
        right = eco.build_prompt(CATEGORY, VARIATION)
        self.assertIsNot(left["branding"], right["branding"])
        pkg = eco.export_package([left], applications=["catalog"])
        left["prompt"] += " Later editable draft."
        self.assertTrue(eco.verify_artifact(pkg))
        left["branding"]["brandColor"] = "local modification"
        self.assertNotEqual(right["branding"]["brandColor"], "local modification")

    def test_cli_rejects_modified_missing_duplicate_and_wrong_receipts(self):
        original = eco.build_prompt(CATEGORY, VARIATION)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "design.json"
            self.assertEqual(self.cli("verify", "--file", str(path)).returncode, 2)
            path.write_text(json.dumps(original), encoding="utf-8")
            valid = self.cli("verify", "--file", str(path), "--kind", "design")
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertTrue(json.loads(valid.stdout)["valid"])
            self.assertEqual(self.cli("verify", "--file", str(path), "--kind", "family").returncode, 2)
            for bad in (dict(original, prompt="Modified"),
                        {k: v for k, v in original.items() if k != "artifact_integrity"}):
                path.write_text(json.dumps(bad), encoding="utf-8")
                rejected = self.cli("verify", "--file", str(path))
                self.assertEqual(rejected.returncode, 2)
                self.assertFalse(json.loads(rejected.stdout)["valid"])
            path.write_text('{"prompt":"x","prompt":"y"}', encoding="utf-8")
            duplicate = self.cli("verify", "--file", str(path))
            self.assertEqual(duplicate.returncode, 2)
            self.assertIn("Duplicate JSON object key", duplicate.stdout)
