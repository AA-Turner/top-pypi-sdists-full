from collections.abc import Callable

from mistralai.evaluations.models import RunEvaluatorRecord, Score, _Score

_MULTIPLE_SCORES_HELP = (
    "get_score() found multiple scores for this evaluator. "
    "Multiple generations exist to account for LLM non-determinism: "
    "each input is scored several times so results can be averaged into a stable metric. "
    "To use get_score() with multiple generations/scores, provide an `aggregate` function, e.g.: "
    "get_score(record, evaluator, aggregate=lambda scores: Score(value=mean(s.value for s in scores))). "
    "Alternatively, use record.output.statistics[evaluator_name] for pre-computed statistics."
)


def get_score(
    record: RunEvaluatorRecord,
    evaluator_name: str,
    *,
    aggregate: Callable[[list[Score]], Score] | None = None,
) -> Score:
    """Get the score for an evaluator from a record.

    When there is exactly one score across all generations, returns it directly.
    When there are multiple scores, requires an explicit ``aggregate`` function.

    Raises if no scores are found or if multiple scores exist without an aggregate.
    """
    all_scores: list[_Score] = [s for g in record.output.generations for s in g.scores.get(evaluator_name, [])]
    scores: list[Score] = [s for s in all_scores if s.status == "success"]
    if not scores:
        msg = f"No scores found for evaluator '{evaluator_name}'"
        raise ValueError(msg)
    if len(scores) == 1:
        return scores[0]
    if aggregate is None:
        msg = f"Found {len(scores)} scores for evaluator '{evaluator_name}'. {_MULTIPLE_SCORES_HELP}"
        raise ValueError(msg)
    return aggregate(scores)
