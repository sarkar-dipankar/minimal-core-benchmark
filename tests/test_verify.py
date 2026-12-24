"""The scoring path must work without the native solver."""

import subprocess
import sys
import unittest
from pathlib import Path
from textwrap import dedent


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
