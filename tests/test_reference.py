"""Check how the reference encoder renders constants without running the solver."""

import unittest

from benchmark.reference import spec_to_asp


class ReferenceTests(unittest.TestCase):
    def test_invalid_variable_names(self):
        for name in ("Alice", "room-1", "slot 2", "_room", "room\n", ""):
            with self.subTest(name=name):
                spec = {"variables": [name], "domains": {name: ["red"]}}
                with self.assertRaises(ValueError) as error:
                    spec_to_asp(spec)
                self.assertEqual(
                    str(error.exception), f"not a safe ASP constant: {name!r}"
                )

    def test_invalid_domain_values(self):
        for value in ("Red", "caf\u00e9", True, 1.5, None):
            with self.subTest(value=value):
                spec = {"variables": ["room"], "domains": {"room": [value]}}
                with self.assertRaisesRegex(ValueError, "not a safe ASP constant"):
                    spec_to_asp(spec)

    def test_identifiers_and_integers_are_rendered_unchanged(self):
        spec = {"variables": ["roomA_1"], "domains": {"roomA_1": ["red", 0, -2]}}
        self.assertEqual(
            spec_to_asp(spec),
            "1 { assign(roomA_1,red); assign(roomA_1,0); assign(roomA_1,-2) } 1.\n"
            "#show assign/2.",
        )
