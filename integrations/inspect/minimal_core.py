"""Evaluate Minimal-Core with Inspect AI."""

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import Score, Scorer, Target, grouped, mean, scorer
from inspect_ai.solver import TaskState, generate

from benchmark.responses import problems, prompt, score_response


@scorer(metrics={"*": [grouped(mean(), "variant")]})
def minimal_core_scorer() -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        spec = problems()[state.sample_id]
        return Score(value=score_response(spec, state.output.completion))

    return score


@task
def minimal_core() -> Task:
    samples = [
        Sample(id=key, input=prompt(spec), metadata={"variant": spec["variant"]})
        for key, spec in problems().items()
    ]
    return Task(dataset=samples, solver=generate(), scorer=minimal_core_scorer())
