"""Checks every file under regulations/ against the shape described in README.md."""

import json
import os
import re
import unittest

from pipelines.core import layout

REGULATIONS_DIR = os.path.join(layout.REPO_ROOT, "regulations")
CONTEXTS = {"urban", "rural", "motorway", "urban_motorway", "motorroad", "urban_motorroad", "living_street"}
VEHICLES = {"default", "motorcycle", "bus", "hgv", "trailer"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def speed_ok(value):
    return value is None or (type(value) is int and 5 <= value <= 200)


def limits(country):
    """Each context's numbers by vehicle, without the section."""
    with open(os.path.join(REGULATIONS_DIR, f"{country}.json"), encoding="utf-8") as handle:
        speed = json.load(handle)["speed"]
    return {context: {k: v for k, v in limit.items() if k != "section"} for context, limit in speed.items()}


class RegulationsTest(unittest.TestCase):
    def test_regulations_tree(self):
        names = sorted(os.listdir(REGULATIONS_DIR))
        self.assertTrue(names, "regulations/ is empty")
        problems = []
        for name in names:
            country, ext = os.path.splitext(name)
            if ext != ".json" or not layout.COUNTRY_RE.match(country):
                problems.append(f"{name}: expected <country>.json")
                continue
            with open(os.path.join(REGULATIONS_DIR, name), encoding="utf-8") as handle:
                doc = json.load(handle)
            if doc.get("country") != country:
                problems.append(f"{name}: country {doc.get('country')!r} does not match the name")
            if doc.get("unit", "km/h") not in ("km/h", "mph"):
                problems.append(f"{name}: unknown unit {doc['unit']!r}")
            law = doc.get("law") or {}
            if not (
                law.get("name") and law.get("url", "").startswith("https://") and DATE_RE.match(law.get("version", ""))
            ):
                problems.append(f"{name}: law needs name, an https url and a YYYY-MM-DD version")
            speed = doc.get("speed") or {}
            if set(speed) != CONTEXTS:
                problems.append(f"{name}: contexts {sorted(set(speed) ^ CONTEXTS)} missing or unknown")
            for context, limit in speed.items():
                if "default" not in limit or not limit.get("section"):
                    problems.append(f"{name}: {context} needs default and section")
                for vehicle, value in limit.items():
                    if vehicle == "section":
                        continue
                    if vehicle not in VEHICLES or not speed_ok(value):
                        problems.append(f"{name}: {context}.{vehicle} = {value!r}")
        self.assertEqual(problems, [])

    def test_poland(self):
        # 104 art. 20; expressways carry the single carriageway's number, the lower one
        self.assertEqual(
            limits("pl"),
            {
                "urban": {"default": 50},
                "rural": {"default": 90, "bus": 70, "hgv": 70, "trailer": 70},
                "motorway": {"default": 140, "bus": 80, "hgv": 80, "trailer": 80},
                "urban_motorway": {"default": 50},
                "motorroad": {"default": 100, "bus": 80, "hgv": 80, "trailer": 80},
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 20},
            },
        )

    def test_slovenia(self):
        # 104 ZPrCP 46.-48. člen; the stricter number where the law has several
        self.assertEqual(
            limits("si"),
            {
                "urban": {"default": 50},
                "rural": {"default": 90, "bus": 80, "hgv": 70},
                "motorway": {"default": 130, "bus": 80, "hgv": 80, "trailer": 100},
                "urban_motorway": {"default": 50},
                "motorroad": {"default": 110, "bus": 80, "hgv": 80, "trailer": 100},
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 10},
            },
        )

    def test_switzerland(self):
        # 105 VRV art. 4a, 5 and SSV art. 22b; the signs, not the town, end a motorway's limit
        motorway = {"default": 120, "bus": 100, "hgv": 80, "trailer": 100}
        motorroad = {"default": 100, "bus": 100, "hgv": 80, "trailer": 100}
        self.assertEqual(
            limits("ch"),
            {
                "urban": {"default": 50},
                "rural": {"default": 80},
                "motorway": motorway,
                "urban_motorway": motorway,
                "motorroad": motorroad,
                "urban_motorroad": motorroad,
                "living_street": {"default": 20},
            },
        )

    def test_croatia(self):
        # 105 ZSPC čl. 53-55; walking pace, which has no number there, is 7
        self.assertEqual(
            limits("hr"),
            {
                "urban": {"default": 50},
                "rural": {"default": 90, "bus": 80, "hgv": 80, "trailer": 80},
                "motorway": {"default": 130, "bus": 100, "hgv": 90, "trailer": 90},
                "urban_motorway": {"default": 50},
                "motorroad": {"default": 110, "bus": 80, "hgv": 80, "trailer": 80},
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 7},
            },
        )

    def test_ukraine(self):
        # 106 PDR 12.4-12.6; a lorry has no number of its own, a motorroad's is the divided road's
        motorroad = {"default": 110, "motorcycle": 80, "bus": 90, "trailer": 80}
        self.assertEqual(
            limits("ua"),
            {
                "urban": {"default": 50},
                "rural": {"default": 90, "motorcycle": 80, "trailer": 80},
                "motorway": {"default": 130, "motorcycle": 80, "bus": 90, "trailer": 80},
                "urban_motorway": {"default": 50},
                "motorroad": motorroad,
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 20},
            },
        )

    def test_romania(self):
        # 106 OUG 195/2002 art. 49, 50; a lorry's is category C1's, the lowest
        self.assertEqual(
            limits("ro"),
            {
                "urban": {"default": 50},
                "rural": {"default": 90, "bus": 80, "hgv": 70, "trailer": 80},
                "motorway": {"default": 130, "bus": 110, "hgv": 90, "trailer": 120},
                "urban_motorway": {"default": 50},
                "motorroad": {"default": 120, "bus": 100, "hgv": 85, "trailer": 110},
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 20},
            },
        )

    def test_austria(self):
        # 103 StVO § 20, § 76b and KDV § 58; walking pace, which has no number there, is 5
        motorway = {"default": 130, "bus": 100, "hgv": 80, "trailer": 80}
        self.assertEqual(
            limits("at"),
            {
                "urban": {"default": 50},
                "rural": {"default": 100, "bus": 80, "hgv": 70, "trailer": 70},
                "motorway": motorway,
                "urban_motorway": motorway,
                "motorroad": {"default": 100, "bus": 100, "hgv": 80, "trailer": 80},
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 5},
            },
        )

    def test_germany(self):
        # 103 StVO § 3, § 18 and Anlage 3; a car has no limit on a motorway
        motorway = {"default": None, "bus": 80, "hgv": 80, "trailer": 80}
        self.assertEqual(
            limits("de"),
            {
                "urban": {"default": 50},
                "rural": {"default": 100, "bus": 80, "hgv": 60, "trailer": 80},
                "motorway": motorway,
                "urban_motorway": motorway,
                "motorroad": {"default": 100, "bus": 80, "hgv": 60, "trailer": 80},
                "urban_motorroad": {"default": 50},
                "living_street": {"default": 7},
            },
        )


if __name__ == "__main__":
    unittest.main()
