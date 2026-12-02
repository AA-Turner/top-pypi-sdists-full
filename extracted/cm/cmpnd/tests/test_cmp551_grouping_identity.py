"""CMP-551: validation-set identity + metric-hash stability for comparable groups.

The optimization-run comparability grouping key (serve's ComparableGroups) must
be stable across trainset changes and identical on both sides of the wire. These
pin the SDK half:

- ``compute_valset_identity_hash`` reads only the sorted validation input-hash
  list, so it is invariant to trainset resample/reshuffle and order-independent,
  and matches a golden constant serve's test also asserts (cross-language pin).
- ``compute_metric_hash`` keys on the module-qualified name, so it is identical
  across a source-rich and a frozen environment and across cosmetic source
  edits, and is never empty.
"""

from __future__ import annotations

import functools

from cmpnd import identity
from cmpnd.optimizers import tracker

# Golden vector shared with serve (TestValsetIdentityHashGolden in
# serve/internal/platform/pg/optimization_comparable_groups_test.go). Both sides
# hash the same sorted input-hash list to this exact constant — the cross-language
# agreement that lets serve re-derive the key SDK-pushed runs carry.
GOLDEN_INPUT_HASHES = ["h_aaa", "h_bbb", "h_ccc"]
GOLDEN_IDENTITY_HASH = "f1db64fc55db8691"


class TestValsetIdentityHash:
    def test_golden_vector(self):
        assert identity.compute_valset_identity_hash(GOLDEN_INPUT_HASHES) == GOLDEN_IDENTITY_HASH

    def test_order_independent(self):
        assert identity.compute_valset_identity_hash(["h_ccc", "h_aaa", "h_bbb"]) == GOLDEN_IDENTITY_HASH

    def test_empty_is_blank(self):
        assert identity.compute_valset_identity_hash([]) == ""

    def test_any_blank_entry_is_blank(self):
        # A blank per-example hash (SDK couldn't identify inputs) makes the whole
        # set untrustworthy → "", so unrelated all-blank sets don't collide into
        # one false group (CMP-552 review). Guards both all-blank and mixed.
        assert identity.compute_valset_identity_hash(["", ""]) == ""
        assert identity.compute_valset_identity_hash(["", "", ""]) == ""
        assert identity.compute_valset_identity_hash(["h_aaa", ""]) == ""

    def test_differs_when_validation_set_differs(self):
        a = identity.compute_valset_identity_hash(["h_aaa", "h_bbb"])
        b = identity.compute_valset_identity_hash(["h_aaa", "h_zzz"])
        assert a != b

    def test_invariant_to_trainset(self):
        # The key reads only the validation input-hash list, so two runs that
        # share a validation set but differ in trainset produce the same value.
        val = ["h_v1", "h_v2", "h_v3"]
        run_a_val = list(val)  # trainset differs elsewhere; the val list is identical
        run_b_val = list(reversed(val))
        assert identity.compute_valset_identity_hash(run_a_val) == identity.compute_valset_identity_hash(run_b_val)


class TestToApiDictEmitsIdentity:
    def _tracker_with_datasets(self, trainset, valset):
        trk = tracker.OptimizationTracker(optimizer_type="GEPA", program_name="Prog")
        trk._trainset = trainset
        trk._valset = valset
        # Leave trainset_hash / valset_individual_hash empty so to_api_dict skips
        # the dataset_sync push path (no network) while still emitting the hashes.
        return trk

    def test_emits_valset_identity_hash(self):
        valset = [{"question": "a", "answer": "1"}, {"question": "b", "answer": "2"}]
        trk = self._tracker_with_datasets([{"question": "t", "answer": "0"}], valset)
        data = trk.to_api_dict()
        assert "valset_identity_hash" in data
        assert data["valset_identity_hash"] == identity.compute_valset_identity_hash(data["val_example_hashes"])
        assert data["valset_identity_hash"] != ""

    def test_identity_unchanged_when_trainset_changes(self):
        valset = [{"question": "a", "answer": "1"}, {"question": "b", "answer": "2"}]
        d1 = self._tracker_with_datasets([{"question": "t1"}], valset).to_api_dict()
        d2 = self._tracker_with_datasets([{"question": "t2"}, {"question": "t3"}], valset).to_api_dict()
        assert d1["valset_identity_hash"] == d2["valset_identity_hash"]
        # The combined dataset membership (train hashes) genuinely differs.
        assert d1["train_example_hashes"] != d2["train_example_hashes"]


def _metric_source_v1(gold, pred, trace=None):
    return gold == pred


def _metric_source_v2(gold, pred, trace=None):
    # A cosmetic edit: an added comment + reflowed whitespace.
    return gold == pred


class _CallableMetric:
    def __call__(self, gold, pred, trace=None):
        return gold == pred


class TestMetricHash:
    def test_never_empty_for_function(self):
        assert len(identity.compute_metric_hash(_metric_source_v1)) == 16

    def test_deterministic(self):
        assert identity.compute_metric_hash(_metric_source_v1) == identity.compute_metric_hash(_metric_source_v1)

    def test_independent_of_source_availability(self):
        # Env-stability: a function whose source is NOT retrievable (built via
        # exec, so inspect.getsource raises OSError) must hash the same as a
        # normally-defined function with the same module + qualname. The old
        # source-based hash produced two different values here; the name-based
        # hash produces one.
        ns: dict = {}
        exec("def _metric_source_v1(gold, pred, trace=None):\n    return gold == pred", ns)  # noqa: S102
        frozen = ns["_metric_source_v1"]
        frozen.__module__ = _metric_source_v1.__module__
        assert identity.compute_metric_hash(frozen) == identity.compute_metric_hash(_metric_source_v1)

    def test_stable_across_cosmetic_edit(self):
        # Two same-named metrics differing only in comments/whitespace hash the
        # same once we normalize their names to match (the rename-free edit case).
        v2 = _metric_source_v2
        v2_as_v1_name = functools.wraps(_metric_source_v1)(lambda *a, **k: v2(*a, **k))
        # functools.wraps copies __qualname__/__module__ from v1 onto the wrapper.
        assert identity.compute_metric_hash(v2_as_v1_name) == identity.compute_metric_hash(_metric_source_v1)

    def test_never_empty_for_nameless_callable(self):
        # A callable instance has no __qualname__/__name__; the hash falls back to
        # its type's qualified name (deterministic), never empty, never a repr()
        # memory address.
        m = _CallableMetric()
        h1 = identity.compute_metric_hash(m)
        h2 = identity.compute_metric_hash(_CallableMetric())
        assert len(h1) == 16
        assert h1 == h2
