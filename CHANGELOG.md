# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `python -m benchmark.build_dataset --check` compares regenerated labels with the shipped files without writing (#9).
- 77 constraint-satisfaction and optimization instances across seven domains, each
  with a natural-language description and a machine-checkable specification.
- Deterministic, LLM-independent oracle that scores assignments for constraint
  satisfaction, feasibility and objective value.
- Links to the arXiv paper (2608.14771) and the Hugging Face dataset, and arXiv
  entries in the citations.

### Fixed
- The reference encoder rejects ids and values that aren't safe ASP constants instead of mis-encoding them (#8).
- The oracle (`benchmark.verify`) imports without clingo installed (#6).

[Unreleased]: https://github.com/sarkar-dipankar/minimal-core-benchmark/commits/main
