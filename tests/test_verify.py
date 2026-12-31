"""The scoring path must work without the native solver."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from textwrap import dedent

from benchmark.verify import verify

PROBLEMS = Path(__file__).resolve().parents[1] / "benchmark" / "problems"


class OracleTests(unittest.TestCase):
    def test_verify_without_clingo(self):
        # A fresh interpreter avoids cached modules from any solver tests.
        code = dedent("""
            import json
            import sys
            from pathlib import Path
            from types import SimpleNamespace

            sys.modules["clingo"] = None
            from benchmark.verify import parse_assign_atoms, verify

            atom = SimpleNamespace(name="assign", arguments=('"w1_d1"', "on"))
            assert parse_assign_atoms([atom]) == {"w1_d1": "on"}
            spec = json.loads(Path("benchmark/problems/sched5w5d.json").read_text(encoding="utf-8"))
            assert verify(spec, spec["_reference_witness"]).feasible is True
        """)
        subprocess.run([sys.executable, "-S", "-c", code], cwd=Path(__file__).resolve().parents[1], check=True)

    def test_global_capacity_ignores_unknown_variables(self):
        for name in ("tt5_3slot.json", "seat6_2x3_tight.json"):
            with self.subTest(name=name):
                spec = json.loads((PROBLEMS / name).read_text(encoding="utf-8"))
                witness = spec["_reference_witness"]
                if name == "tt5_3slot.json":
                    # The shipped timetable has no capacity constraint; add a
                    # tight global cap without changing the on-disk instance.
                    spec["constraints"].append(
                        {"type": "capacity", "value": "mon", "max": 3}
                    )
                cap = next(c for c in spec["constraints"] if c["type"] == "capacity")
                extras = {f"extra{i}": cap["value"] for i in range(5)}
                self.assertTrue(verify(spec, witness).feasible)
                result = verify(spec, {**witness, **extras})
                self.assertEqual(result.hard_satisfied, result.hard_total)
                self.assertEqual(result.csr, 1.0)
                self.assertEqual(result.violations, [
                    f"unknown_variable: {key}" for key in extras
                ])
                self.assertTrue(result.fully_assigned)
                self.assertFalse(result.feasible)

    def test_unknown_variables_cannot_satisfy_count_constraints(self):
        for kind, bound in (("min_count", "min"), ("exact_count", "count")):
            with self.subTest(kind=kind):
                spec = {
                    "variables": ["a", "b"],
                    "domains": {"a": ["on", "off"], "b": ["on", "off"]},
                    "constraints": [{"type": kind, "value": "on", bound: 2}],
                }
                result = verify(spec, {"a": "on", "b": "off", "extra": "on"})
                self.assertEqual(result.hard_satisfied, 0)
                self.assertFalse(result.feasible)
                self.assertIn("unknown_variable: extra", result.violations)
                self.assertTrue(any(v.startswith(kind + "(") for v in result.violations))
                self.assertTrue(verify(spec, {"a": "on", "b": "on"}).feasible)

    def test_all_shipped_reference_witnesses(self):
        checked = 0
        for path in sorted(PROBLEMS.glob("*.json")):
            spec = json.loads(path.read_text(encoding="utf-8"))
            witness = spec.get("_reference_witness")
            if witness is not None:
                checked += 1
                with self.subTest(problem=path.name):
                    result = verify(spec, witness)
                    self.assertTrue(result.feasible)
                    self.assertEqual(result.violations, [])
        self.assertGreater(checked, 0)
