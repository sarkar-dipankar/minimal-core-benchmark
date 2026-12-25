"""Use the same local questions and oracle as the Inspect task."""

from datasets import Dataset

from benchmark.responses import problems, prompt, score_response


def load_dataset(variant=None, **kwargs):
    rows = [
        {"id": key, "prompt": prompt(spec)}
        for key, spec in problems().items()
        if variant is None or spec["variant"] == variant
    ]
    if not rows:
        raise ValueError(f"No Minimal-Core problems for variant {variant!r}")
    return {"test": Dataset.from_list(rows)}


def process_results(doc, results):
    scores = score_response(problems()[doc["id"]], results[0])
    return {key: value for key, value in scores.items() if value is not None}
