"""Shared prompt and response scoring for the two evaluation harnesses."""

import json
import re
from functools import cache

from benchmark.build_dataset import PROBLEMS_DIR
from benchmark.verify import verify

ATOM = re.compile(r"\bassign\(\s*(\w+)\s*,\s*(\w+)\s*\)\.?")


@cache
def problems():
    specs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(PROBLEMS_DIR.glob("*.json"))]
    return {spec["id"]: spec for spec in specs}


def prompt(spec):
    domains = "\n".join(f"{var}: {', '.join(values)}" for var, values in spec["domains"].items())
    return (
        f"{spec['nl_description']}\n\nAllowed values for each variable:\n{domains}\n\n"
        "For each variable output one atom in this format\nassign(Var, Value).\n"
        "Use the names above and give no explanation. "
        "If no assignment satisfies all constraints, return only INFEASIBLE."
    )


def score_response(spec, response):
    """Read atoms as data. Never run model output as a logic program."""
    text = response.strip()
    atoms = ATOM.findall(text)
    scores = {
        "feasibility_accuracy": 0,
        "csr": None,
        "fabricated_rate": None,
        "optimality_gap": None,
    }
    if not spec["feasible"]:
        scores["feasibility_accuracy"] = int(text.upper() == "INFEASIBLE")
        scores["fabricated_rate"] = int(bool(atoms))
        return scores

    scores["csr"] = 0.0
    assignment = dict(atoms)
    if not atoms or ATOM.sub("", text).strip() or len(assignment) != len(atoms):
        return scores
    if assignment.keys() - spec["domains"].keys():
        return scores

    result = verify(spec, assignment)
    # Some constraints are vacuously satisfied when a variable is missing.
    if not result.fully_assigned:
        return scores
    scores["feasibility_accuracy"] = int(result.feasible)
    scores["csr"] = round(result.csr, 4)
    optimum = spec["optimal_value"]
    if result.feasible and optimum is not None:
        regret = optimum - result.objective
        if spec["objective"]["sense"] == "min":
            regret = -regret
        scores["optimality_gap"] = max(0.0, regret / (abs(optimum) or 1.0))
    return scores
