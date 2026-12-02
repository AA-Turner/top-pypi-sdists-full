from mistralai.evaluations.optimization import pareto
from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization.types import Candidate


def _cand(name: str, scores: list[float], *, passed: bool = True) -> Candidate:
    return Candidate(
        overrides={},
        gen=name,
        parent_id=None,
        instance_scores=scores,
        aggregate=sum(scores) / len(scores) if scores else 0.0,
        passed_goals=passed,
    )


def test_dominates_per_instance() -> None:
    strong = _cand("a", [0.8, 0.9])
    weak = _cand("b", [0.5, 0.5])
    assert pareto.dominates(strong, weak)
    assert not pareto.dominates(weak, strong)


def test_no_domination_when_trade_off() -> None:
    # a wins instance 0, b wins instance 1 — neither dominates (Pareto keeps both).
    a = _cand("a", [0.9, 0.2])
    b = _cand("b", [0.2, 0.9])
    assert not pareto.dominates(a, b)
    assert not pareto.dominates(b, a)


def test_dominated_by_any() -> None:
    strong = _cand("strong", [0.9, 0.9])
    weak = _cand("weak", [0.3, 0.3])
    assert pareto.dominated_by_any(weak, [strong])
    assert not pareto.dominated_by_any(strong, [weak])


def test_update_frontier_keeps_non_dominated() -> None:
    a = _cand("a", [0.9, 0.2])
    b = _cand("b", [0.2, 0.9])
    frontier = pareto.update_frontier([a], b)
    assert {c.gen for c in frontier} == {"a", "b"}


def test_update_frontier_drops_dominated() -> None:
    weak = _cand("weak", [0.3, 0.3])
    strong = _cand("strong", [0.9, 0.9])
    frontier = pareto.update_frontier([weak], strong)
    assert [c.gen for c in frontier] == ["strong"]


def test_update_frontier_skips_dominated_candidate() -> None:
    strong = _cand("strong", [0.9, 0.9])
    weak = _cand("weak", [0.3, 0.3])
    frontier = pareto.update_frontier([strong], weak)
    assert [c.gen for c in frontier] == ["strong"]


def test_select_parent_favours_frequent_winner() -> None:
    rng = DeterministicRng(0)
    # `often` tops instances 0 and 1, `rare` only instance 2 → often takes more picks.
    archive = [_cand("often", [0.9, 0.9, 0.1]), _cand("rare", [0.1, 0.1, 0.9])]
    picks = [pareto.select_parent(archive, rng).gen for _ in range(30)]
    assert picks.count("often") > picks.count("rare")


def test_select_parent_is_reproducible() -> None:
    archive = [_cand("a", [0.6, 0.2]), _cand("b", [0.2, 0.6])]
    first = pareto.select_parent(archive, DeterministicRng(7)).gen
    second = pareto.select_parent(archive, DeterministicRng(7)).gen
    assert first == second


def test_select_winner_prefers_gate_then_mean_then_child() -> None:
    # Best mean wins.
    assert pareto.select_winner([_cand("0", [0.5, 0.5]), _cand("2", [0.8, 0.8])]).gen == "2"
    # A gate-passer beats a higher-mean gate-failer.
    passer = _cand("1", [0.6, 0.6], passed=True)
    failer = _cand("3", [0.9, 0.9], passed=False)
    assert pareto.select_winner([passer, failer]).gen == "1"
    # Tie on mean → prefer the more recently evolved candidate.
    assert pareto.select_winner([_cand("1", [0.7, 0.7]), _cand("4", [0.7, 0.7])]).gen == "4"
