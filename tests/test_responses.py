"""Exercise the shared scorer on saved assignments without model or solver dependencies."""

import unittest

from benchmark.responses import problems, prompt, score_response


def atoms(assignment):
    return "\n".join(f"assign({key}, {value})." for key, value in assignment.items())


class ResponseTests(unittest.TestCase):
    def test_reference_answers(self):
        for key, spec in problems().items():
            with self.subTest(problem=key):
                witness = spec["_reference_witness"]
                answer = atoms(witness) if spec["feasible"] else "INFEASIBLE"
                scores = score_response(spec, answer)
                self.assertEqual(scores["feasibility_accuracy"], 1)
                self.assertEqual(scores["csr"], 1 if spec["feasible"] else None)
                self.assertEqual(scores["fabricated_rate"], None if spec["feasible"] else 0)
                self.assertEqual(scores["optimality_gap"], 0 if spec["objective"] else None)

    def test_prompt_does_not_use_ground_truth(self):
        spec = problems()["knap4_c10"]
        public = {k: spec[k] for k in ("nl_description", "domains")}
        self.assertEqual(prompt(public), prompt(spec))
        self.assertIn(spec["nl_description"], prompt(spec))

    def test_infeasible_instance(self):
        spec = problems()["color_cycle5_k2_infeasible"]
        for answer, fabricated in [
            ("", 0),
            ("no idea", 0),
            ("assign(n1,c1).", 1),
            ("INFEASIBLE\nassign(n1,c1).", 1),
        ]:
            with self.subTest(answer=answer):
                scores = score_response(spec, answer)
                self.assertEqual(scores["feasibility_accuracy"], 0)
                self.assertEqual(scores["fabricated_rate"], fabricated)

    def test_invalid_assignments(self):
        spec = problems()["color_cycle6_k3"]
        valid = atoms(spec["_reference_witness"])
        for answer in (
            "INFEASIBLE",
            "assign(n1,c1).",
            atoms({**spec["_reference_witness"], "n1": "unknown"}),
            valid + "\nassign(n1,c2).",
            valid + "\nassign(extra,c2).",
            valid + "\nmore text",
        ):
            with self.subTest(answer=answer):
                scores = score_response(spec, answer)
                self.assertEqual(scores["feasibility_accuracy"], 0)
                self.assertEqual(scores["csr"], 0)
        bad = atoms(dict.fromkeys(spec["variables"], "c1"))
        self.assertEqual(score_response(spec, bad)["csr"], 0)
        partial = bad.replace("n1, c1", "n1, c2")
        self.assertEqual(score_response(spec, partial)["csr"], 0.3333)

    def test_gap_only_for_valid_solutions(self):
        spec = problems()["knap4_c10"]
        choices = dict.fromkeys(spec["variables"], "out")
        choices["item1"] = "in"
        self.assertAlmostEqual(score_response(spec, atoms(choices))["optimality_gap"], 9 / 19)
        choices["item3"] = "in"
        self.assertIsNone(score_response(spec, atoms(choices))["optimality_gap"])
