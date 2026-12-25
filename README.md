# Minimal-Core Benchmark

[![License](https://img.shields.io/github/license/sarkar-dipankar/minimal-core-benchmark)](LICENSE)

A benchmark of **77 constraint-satisfaction and optimization instances** across seven
domains, each paired with a natural-language description and a machine-checkable
specification, together with a **deterministic oracle** that scores any assignment for
constraint satisfaction, feasibility, and objective value.

This is the benchmark and oracle released with the paper *From Errors to Proofs:
Minimal-Core-Guided Repair for Neuro-Symbolic Constraint Solving* (IJCAI-ECAI 2026,
LogiSymb workshop; [arXiv:2608.14771](https://arxiv.org/abs/2608.14771)). It is designed to measure the fidelity of language-model
autoformalization and to evaluate LLM + solver pipelines against prompting baselines with
an exact, leakage-free ground truth.

- Paper: https://arxiv.org/abs/2608.14771
- Dataset on Hugging Face: https://huggingface.co/datasets/skelfresearch/minimal-core-benchmark

## What is in here

| Path | Contents |
|------|----------|
| `benchmark/problems/*.json` | The 77 instances. Each carries the NL description, the decision variables and their value domains, a structured constraint list, the objective (if any), and the **ground-truth `feasible` / `optimal_value` labels**. |
| `benchmark/verify.py` | The **oracle**: scores an assignment (`{var: value}`) against a spec, independently of the system that produced it. Never trusts model output. |
| `benchmark/reference.py` | The **trusted encoder**: maps a structured spec (not the NL text) to canonical ASP and computes feasibility/optimum by construction. Used to label instances and as the gold reference for the optimality gap. |
| `benchmark/generators.py`, `benchmark/build_dataset.py` | Regenerate the dataset from scratch. |
| `savanty/asp_runtime.py` | Minimal clingo wrapper the oracle and reference encoder depend on. |

### Dataset composition

- **Domains** (77 total): graph coloring (19), scheduling (12), knapsack (11),
  team assignment (11), seating (9), timetabling (9), Latin square (6).
- **Variants**: feasible (25), tight (17, numerically tight but solvable),
  infeasible (14, the correct behavior is to report unsatisfiability), stress (11, larger),
  xl (10, 20 to 120 decision variables, feasibility-only).
- **Ground truth**: 63 feasible, 14 infeasible.

### The decision contract

Every instance expresses its decisions through a single `assign(Var, Value)` relation:
each decision variable is bound to exactly one value from its domain. This uniform
representation lets **one oracle score every system** — the symbolic pipeline or any
prompting baseline — across every domain (a coloring, a roster, a seating, a knapsack
packing are all just sets of `assign` atoms).

## Installation

Scoring assignments with `benchmark.verify` requires only the Python 3.10+ standard library.
Install [clingo](https://potassco.org/clingo/) only to recompute labels with
`benchmark.reference` or regenerate the dataset with `benchmark.build_dataset`.

```bash
pip install clingo
```

## Usage

Run everything from the repository root so `benchmark` and `savanty` import as packages.

**Score an assignment with the oracle:**

```python
import json
from benchmark.verify import verify

spec = json.load(open("benchmark/problems/sched5w5d.json"))
assignment = spec["_reference_witness"]      # a known-valid assignment
result = verify(spec, assignment)
print(result.feasible, result.csr)           # True 1.0
```

**Recompute ground truth from a spec (trusted, LLM-independent):**

```python
import json
from benchmark.reference import ground_truth

spec = json.load(open("benchmark/problems/color_k4_k3_infeasible.json"))
print(ground_truth(spec)["feasible"])        # False — 4-clique needs 4 colors
```

**Report an infeasible instance correctly** means returning *no assignment* (or an
explicit infeasibility report); committing to any assignment on an infeasible instance is
scored as a fabricated solution.

## Evaluate a language model

Both integrations use the local problem files and the same scorer. The model
receives the natural-language description and the allowed values for each
variable. It should return one atom such as `assign(w1_d1,on).` per variable,
or just `INFEASIBLE`. The scorer reads atoms as text and calls `verify`.
Blank replies, extra prose, repeated or missing variables, unknown names and
out-of-domain values fail the format check. Only an explicit infeasibility
report earns credit on an infeasible instance.

Run either example from the repository root. Both use an offline mock model to
check the setup. For real scores, replace the mock with your configured model.

**Inspect AI** (Python 3.11+, tested with 0.3.298) reports overall means and
breakdowns by variant. Replace `mockllm/model` with a provider/model name.

```bash
python -m pip install inspect-ai
PYTHONPATH=. inspect eval integrations/inspect/minimal_core.py --model mockllm/model
```

**LM Evaluation Harness** (tested with 0.4.13) reports overall means. To limit
the evaluation to a variant, add e.g. `--metadata '{"variant":"tight"}'`.

```bash
python -m pip install lm-eval
PYTHONPATH=. lm-eval run --include_path integrations/lm_eval --tasks minimal_core --model dummy
```

| Metric | Samples included |
|---|---|
| `feasibility_accuracy` | All 77. A valid solution or a correct infeasibility report scores 1. |
| `csr` | The 63 feasible instances. Mean fraction of hard constraints satisfied. Round each rate to four decimals and count format failures as zero. |
| `fabricated_rate` | The 14 infeasible instances. Any assignment atom counts as a fabricated solution, even alongside an infeasibility report. |
| `optimality_gap` | Valid solutions to optimization instances only. Regret divided by the absolute optimum (or 1 for zero). Lower is better. |

The different sample counts are intentional. A run without a valid optimization
solution has no defined gap. To check the scorer against the shipped answers
without installing either harness, run `python -m unittest discover -s tests`.

## Reproducibility check

Recomputing the feasibility label of every instance from its spec agrees with the shipped
label on all 77 instances (checked with clingo 5.8.0).

## License

Released under the MIT License (see `LICENSE`).

## Releasing

To cut a release:

1. Move the entries under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md) into a new `## [X.Y.Z] - YYYY-MM-DD` section and add its compare link.
2. Tag that commit `vX.Y.Z` and push the tag: `git tag vX.Y.Z && git push origin vX.Y.Z`.

The release workflow then creates the GitHub Release with that CHANGELOG section as its notes. It fails if the section is missing.

## Citation

If you use this benchmark, please cite:

```bibtex
@inproceedings{sarkar2026minimalcore,
  title     = {From Errors to Proofs: Minimal-Core-Guided Repair for
               Neuro-Symbolic Constraint Solving},
  author    = {Sarkar, Dipankar},
  booktitle = {IJCAI-ECAI 2026 Workshop on Logic and Symbolic Reasoning (LogiSymb)},
  year      = {2026},
  eprint    = {2608.14771},
  archivePrefix = {arXiv},
  url       = {https://arxiv.org/abs/2608.14771}
}
```
