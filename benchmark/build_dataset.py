"""Generate the benchmark: label every spec with ground truth and write JSON files.

Run:  .venv/bin/python -m benchmark.build_dataset
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from benchmark.generators import all_instances
from benchmark.reference import ground_truth
from benchmark.verify import verify

PROBLEMS_DIR = Path(__file__).parent / "problems"
CHECK_FIELDS = ("feasible", "optimal_value", "constraints", "variables", "domains")


def build(write: bool = True) -> list[dict]:
    specs = all_instances()
    labelled = []
    mismatches = []
    for spec in specs:
        gt = ground_truth(spec)
        spec["feasible"] = gt["feasible"]
        spec["optimal_value"] = gt["optimal_value"]
        # Keep a reference witness for debugging (not shown to any solver).
        spec["_reference_witness"] = gt["witness"]

        variant = spec["variant"]
        if variant == "infeasible" and gt["feasible"]:
            mismatches.append(f"{spec['id']}: labelled infeasible but a solution exists")
        if variant in ("feasible", "tight", "stress", "xl") and not gt["feasible"]:
            mismatches.append(f"{spec['id']}: labelled {variant} but is infeasible")
        labelled.append(spec)

    if mismatches:
        raise SystemExit("Variant/ground-truth mismatches:\n  " + "\n  ".join(mismatches))

    if write:
        PROBLEMS_DIR.mkdir(parents=True, exist_ok=True)
        for spec in labelled:
            (PROBLEMS_DIR / f"{spec['id']}.json").write_text(json.dumps(spec, indent=2))

    return labelled


def compare_dataset(labelled: list[dict], directory: Path) -> list[str]:
    """Compare regenerated labels and problem data without changing the shipped files."""
    differences = []
    files = {path.stem: path for path in directory.glob("*.json")}
    for spec in labelled:
        name = spec["id"]
        # Different solver versions may choose different optimal assignments.
        if spec["feasible"]:
            result = verify(spec, spec["_reference_witness"])
            if not result.feasible or result.objective != spec["optimal_value"]:
                differences.append(f"{name}: _reference_witness failed verification")

        path = files.pop(name, None)
        if path is None:
            differences.append(f"{name}: missing file")
            continue
        try:
            shipped = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            differences.append(f"{name}: cannot read JSON: {error}")
            continue
        if not isinstance(shipped, dict):
            differences.append(f"{name}: expected a JSON object")
            continue
        for field in ("id", *CHECK_FIELDS):
            actual = shipped.get(field, object())
            expected = spec[field]
            # JSON true and false are distinct from the numbers 1 and 0.
            if actual != expected or isinstance(actual, bool) != isinstance(expected, bool):
                differences.append(f"{name}: {field} differs")

    differences.extend(f"{name}: extra file" for name in sorted(files))
    return differences


def summary(labelled: list[dict]) -> str:
    from collections import Counter

    by_domain = Counter(s["domain"] for s in labelled)
    by_variant = Counter(s["variant"] for s in labelled)
    n_opt = sum(1 for s in labelled if s["optimal_value"] is not None)
    lines = [f"Total instances: {len(labelled)}"]
    lines.append("By domain: " + ", ".join(f"{k}={v}" for k, v in sorted(by_domain.items())))
    lines.append("By variant: " + ", ".join(f"{k}={v}" for k, v in sorted(by_variant.items())))
    lines.append(f"Optimisation instances (with optimum): {n_opt}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate the benchmark dataset.")
    parser.add_argument("--check", action="store_true", help="compare with the shipped JSON without writing")
    args = parser.parse_args(argv)
    labelled = build(write=not args.check)
    if args.check:
        differences = compare_dataset(labelled, PROBLEMS_DIR)
        if differences:
            print("\n".join(differences))
            return 1
        print(f"{len(labelled)} instances match ({', '.join(CHECK_FIELDS)}).")
        return 0

    print(summary(labelled))
    print(f"\nWrote {len(labelled)} problems to {PROBLEMS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
