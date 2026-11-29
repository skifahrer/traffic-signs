#!/usr/bin/env python3
"""Tests for traffic signs' own checks in `tools/ready/custom/checks.py`."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import core  # noqa: E402

checks = core.load_custom()


def reached(path):
    return [check.name for check in checks.CHECKS if core.covered(check, [path])]


class CheckTests(unittest.TestCase):
    """74 the checks moved from tools/ready_repo.py run and cover what they did."""

    def test_74_python_runs_ruff_format_and_the_unit_tests(self):
        self.assertEqual(reached("pipelines/sk.py"), ["ruff", "format", "unit tests"])

    def test_74_sign_data_runs_only_the_unit_tests(self):
        for path in ("signs/sk/a.svg", "names/sk.json", "regulations/sk.json", "viewer/index.html"):
            self.assertEqual(reached(path), ["unit tests"], path)

    def test_74_ruff_toml_runs_ruff(self):
        self.assertEqual(reached("ruff.toml"), ["ruff"])

    def test_74_lint_comes_before_the_unit_tests_which_wait(self):
        parts = {check.name: check.part for check in checks.CHECKS}
        self.assertEqual(parts, {"ruff": "lint", "format": "lint", "unit tests": "unit"})
        self.assertTrue(next(c for c in checks.CHECKS if c.name == "unit tests").waits)

    def test_74_ruff_is_pinned_and_format_gets_the_paths(self):
        by_name = {check.name: check for check in checks.CHECKS}
        self.assertEqual({by_name["ruff"].tool, by_name["format"].tool}, {checks.RUFF})
        self.assertTrue(by_name["format"].on_paths)


if __name__ == "__main__":
    unittest.main()
