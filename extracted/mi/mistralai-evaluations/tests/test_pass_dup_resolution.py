import pytest

from mistralai.evaluations.statistic import Statistic, StatisticSpec, resolve_pass_statistic_k


def test_pass_statistic_k_none_colliding_with_explicit_k_is_rejected() -> None:
    specs: list[StatisticSpec] = [Statistic.pass_at(threshold=1), Statistic.pass_at(k=3, threshold=1)]
    with pytest.raises(ValueError, match="pass_at_3"):
        resolve_pass_statistic_k(specs, 3)
    assert resolve_pass_statistic_k(specs, 5) is not None
