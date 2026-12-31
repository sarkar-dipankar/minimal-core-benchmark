"""Exercise the dataset check without invoking the solver."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from benchmark import build_dataset


class DatasetCheckTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        original = build_dataset.PROBLEMS_DIR / "knap4_c10.json"
        self.spec = json.loads(original.read_text(encoding="utf-8"))
        self.path = self.directory / original.name

    def check(self):
        output = io.StringIO()
        with (
            patch.object(build_dataset, "PROBLEMS_DIR", self.directory),
            patch.object(build_dataset, "build", return_value=[self.spec]) as build,
            redirect_stdout(output),
        ):
            status = build_dataset.main(["--check"])
        build.assert_called_once_with(write=False)
        return status, output.getvalue()

    def test_changed_labels_are_reported_without_rewriting_the_file(self):
        for field, value in [("optimal_value", self.spec["optimal_value"] + 1), ("feasible", 1)]:
            with self.subTest(field=field):
                changed = {**self.spec, field: value}
                self.path.write_text(json.dumps(changed), encoding="utf-8")
                before = self.path.read_bytes()
                status, output = self.check()
                self.assertEqual(status, 1)
                self.assertIn(f"knap4_c10: {field}", output)
                self.assertEqual(self.path.read_bytes(), before)

    def test_verifies_regenerated_witness_instead_of_comparing_it(self):
        self.path.write_text(json.dumps(dict(self.spec, _reference_witness=None)), encoding="utf-8")
        self.assertEqual(self.check()[0], 0)
        # Leaving every item out is feasible but does not achieve the optimum.
        self.spec["_reference_witness"] = dict.fromkeys(self.spec["variables"], "out")
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("knap4_c10: _reference_witness", output)

    def test_missing_and_extra_instances(self):
        extra = self.directory / "extra.json"
        extra.write_text("{}", encoding="utf-8")
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("knap4_c10: missing", output)
        self.assertIn("extra: extra", output)
        self.assertFalse(self.path.exists())
        self.assertEqual(extra.read_bytes(), b"{}")

    def test_missing_null_label_on_an_infeasible_instance(self):
        original = build_dataset.PROBLEMS_DIR / "color_k4_k3_infeasible.json"
        spec = json.loads(original.read_text(encoding="utf-8"))
        path = self.directory / original.name
        path.write_text(json.dumps(spec), encoding="utf-8")
        self.assertEqual(build_dataset.compare_dataset([spec], self.directory), [])
        changed = spec.copy()
        del changed["optimal_value"]
        path.write_text(json.dumps(changed), encoding="utf-8")
        self.assertEqual(build_dataset.compare_dataset([spec], self.directory),
                         ["color_k4_k3_infeasible: optimal_value differs"])
