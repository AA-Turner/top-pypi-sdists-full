import fcntl
import json
from contextlib import ExitStack

import pytest

from cosmosforge.core.k8s.cluster import _load_settings, cluster_scope
from cosmosforge.core.k8s.review import review_slot


def test_review_slots_are_independent_and_released_at_production_capacity(tmp_path):
    lock = tmp_path / "cluster.kubeconfig"
    with ExitStack() as stack:
        for _ in range(280):
            stack.enter_context(review_slot(lock, 280))
        for index in range(280):
            with lock.with_suffix(f".review-{index}.lock").open("a") as slot:
                with pytest.raises(BlockingIOError):
                    fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for index in range(280):
        with lock.with_suffix(f".review-{index}.lock").open("a") as slot:
            fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)


@pytest.mark.parametrize("limit", [1, 120, 121, 280, 0, 281, True, 1.5])
def test_cluster_and_slot_validation_agree(tmp_path, limit):
    kubeconfig = tmp_path / "kubeconfig"
    kubeconfig.touch()
    path = tmp_path / "cluster.json"
    path.write_text(json.dumps({
        "kubeconfig": str(kubeconfig), "namespace": "test",
        "max_concurrent_reviews": limit,
    }))
    if type(limit) is int and 1 <= limit <= 280:
        assert _load_settings(path)["max_concurrent_reviews"] == limit
        with review_slot(kubeconfig, limit):
            pass
    else:
        with pytest.raises(ValueError, match="1 to 280"):
            _load_settings(path)
        with pytest.raises(ValueError, match="1 to 280"):
            with review_slot(kubeconfig, limit):
                pass


@pytest.mark.parametrize(("number", "kind", "percent", "expected"), [
    (9, "review", 10, True),
    (10, "review", 10, False),
    (1, "tbs-analyze", 10, True),
    (99, "tbs-analyze", 100, True),
    (1, "review", 0, None),
    (1, None, 10, None),
    (None, "review", 10, None),
])
def test_review_canary_scope(tmp_path, number, kind, percent, expected):
    from uuid import UUID

    path = tmp_path / (str(UUID(int=number)) if number is not None else "local")
    config = {"kubeconfig": "/test", "namespace": "test", "review_request_canary_percent": percent}
    cluster = cluster_scope(config, path, review_kind=kind)
    cohort = {"kind": kind, "selected": expected} if expected is not None else None
    assert cluster.get("review_request_canary") == cohort
    assert json.loads((path / "k8s-attempt.json").read_text()) == cluster


def test_review_standard_tier_stays_in_review_scope(tmp_path):
    config = {"kubeconfig": "/test", "namespace": "test", "review_request_canary_percent": 100,
              "review_request_standard_tier": True}
    root = tmp_path / "00000000-0000-4000-8000-000000000000"
    assert "review_request_canary" not in cluster_scope(config, root)
    assert cluster_scope(config, root, review_kind="tbs-analyze")["review_request_canary"] == {
        "kind": "tbs-analyze", "selected": True, "standard_tier": True,
    }
