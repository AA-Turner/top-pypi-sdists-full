"""Checks that the attributes of a loaded model agree, where compiled code trusts it.

``native_state`` runs these once the whole payload is loaded, so a model that
contradicts itself ends in ``pickle.UnpicklingError``.

The training environment's own checks. tests/test_safe_unpickle_contract.py holds this
module equal to its source: change neither here first.
"""

# The source has its own typing style.
# pyright: basic, reportAttributeAccessIssue=false
from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Any

import numpy as np


def _is_a(target: Any, module: str, name: str) -> bool:
    return any(
        (cls.__module__, cls.__qualname__) == (module, name)
        for cls in type(target).__mro__
    )


def _was_fitted(model: Any) -> bool:
    """As scikit-learn asks before it predicts. A fitted model that lacks what a check
    reads is refused, since it may predict from the rest."""
    return any(
        name.endswith("_") and not name.startswith("__") for name in model.__dict__
    )


def _support_vectors_are_sound(machine: Any) -> bool:
    """libsvm takes every array at the size that the class counts give it."""
    fitted = machine.__dict__
    if not _was_fitted(machine):
        return True
    vectors, weights = fitted["support_vectors_"], fitted["_dual_coef_"]
    support, held = fitted["support_"], fitted["_n_support"]
    count, classes = len(support), len(held)
    pairs = classes * (classes - 1) // 2
    trained_on = fitted["shape_fit_"][0]
    kernel, is_sparse = fitted["kernel"], bool(fitted["_sparse"])
    if callable(kernel):
        # It gives one column for each of these rows, and checks their width itself.
        columns, given = None, fitted["_BaseLibSVM__Xfit"].shape[0] == trained_on
    else:
        columns = fitted["n_features_in_"]
        given = kernel != "precomputed" or trained_on == columns
    by_index = callable(kernel) or kernel == "precomputed"
    if machine._impl in ("c_svc", "nu_svc"):
        counted = min(held) >= 0 and sum(held.tolist()) == count
        counted = counted and classes == len(fitted["classes_"])
        chances = (0, pairs)
    else:  # one-class and regression, which count for two classes
        counted, chances = classes == 2, (0,)
    stored = True
    if is_sparse:
        # libsvm wrote every weight, and reads them all back in that order.
        stored = weights.data.size == (classes - 1) * count and not by_index
        if fitted["_effective_probability"]:
            chances = (pairs,)
    return bool(
        _has_format(vectors, "csr") == _has_format(weights, "csr") == is_sparse
        and vectors.shape == ((0, 0) if by_index else (count, columns))
        and weights.shape == (classes - 1, count)
        and fitted["_intercept_"].size == pairs >= 1
        and fitted["_probA"].size == fitted["_probB"].size
        and fitted["_probA"].size in chances
        and np.all((support >= 0) & (support < trained_on))
        and given
        and counted
        and stored
    )


def _has_format(matrix: Any, name: str) -> bool:
    """Whether this is a sparse matrix in that format."""
    return getattr(matrix, "format", None) == name


def _points_match(points: Any, columns: Any) -> bool:
    """Distances are taken to rows as wide as the input, of which there are some."""
    return bool(points.shape[0] and points.shape == (points.shape[0], columns))


def _neighbours_are_sound(model: Any) -> bool:
    fitted = model.__dict__
    if not _was_fitted(model):
        return True
    points, labels = fitted["_fit_X"], fitted.get("_y")
    rows, columns = points.shape
    by_tree = fitted["_fit_method"] != "brute"
    # Fitted on another model, one has no width of its own, but its tree checks.
    expected = fitted.get("n_features_in_", columns if by_tree else None)
    for name in ("effective_metric_params_", "metric_params"):
        settings: dict[str, Any] = fitted[name] or {}
        inverse = settings.get("VI")
        if inverse is not None and np.shape(inverse) != (columns, columns):
            return False
    if labels is not None:
        if len(labels) != rows:
            return False
        # The classes of the nearest rows are counted in one slot for each class.
        if "classes_" in fitted and labels.ndim == 1:  # noqa: SIM102 -- as the source has it
            if not 0 <= labels.min() <= labels.max() < len(fitted["classes_"]):
                return False
    return _points_match(points, expected) and bool(fitted["n_samples_fit_"] == rows)


#: More threads than any machine has; OpenMP ends the process if it cannot start them.
_MOST_THREADS = 4096


def _k_means_is_sound(model: Any) -> bool:
    fitted = model.__dict__
    return not _was_fitted(model) or (
        _points_match(fitted["cluster_centers_"], fitted["n_features_in_"])
        and 1 <= fitted["_n_threads"] <= _MOST_THREADS
    )


def _bisecting_is_sound(model: Any) -> bool:
    """It predicts from the centres in its own tree of clusters, where the root's is
    not read. A damaged tree can lead back to itself."""
    fitted = model.__dict__
    if not _was_fitted(model):
        return True
    width, met = (fitted["n_features_in_"],), set[int]()
    split = [fitted["_bisecting_tree"]]
    while split:
        node = split.pop()
        if id(node) in met:
            return False
        met.add(id(node))
        if node.left is not None:
            split += [node.left, node.right]
            if not node.left.center.shape == node.right.center.shape == width:
                return False
    return True


def _centres_are_sound(model: Any, name: str) -> bool:
    """For a model that gives each row the nearest of its own points."""
    fitted = model.__dict__
    if name not in fitted:  # without them it does not predict
        return True
    points = fitted[name]
    norms = fitted.get("_subcluster_norms")
    return (
        (
            _points_match(points, fitted["n_features_in_"])
            # Affinity propagation that did not converge has none, and says so.
            or (name == "cluster_centers_" and points.shape[0] == 0)
        )
        and (norms is None or norms.shape == points.shape[:1])
    )


def _code_book_is_sound(model: Any) -> bool:
    fitted = model.__dict__
    return not _was_fitted(model) or _points_match(
        fitted["code_book_"], len(fitted["estimators_"])
    )


def _covariance_is_sound(model: Any) -> bool:
    """scipy multiplies by the inverse without asking for its shape."""
    fitted = model.__dict__
    if not _was_fitted(model):
        return True
    square = (fitted["n_features_in_"],) * 2
    inverse = fitted.get("precision_")
    return fitted["covariance_"].shape == square and (
        inverse is None or inverse.shape == square
    )


def _spline_is_sound(spline: Any) -> bool:
    fitted = spline.__dict__
    if "t" not in fitted:  # it hands its work to one that has knots
        return True
    knots, weights, degree = fitted["t"], fitted["c"], fitted["k"]
    return bool(
        knots.ndim == 1
        and len(weights) >= len(knots) - degree - 1
        and np.all(knots[1:] >= knots[:-1])
        and knots[degree] < knots[-degree - 1]
    )


def _numbers_columns(positions: Any) -> bool:
    """A sparse result is built with these as its column numbers, unchecked."""
    return sorted(positions) == list(range(len(positions)))


def _vocabulary_is_sound(vectorizer: Any) -> bool:
    return _numbers_columns(vectorizer.__dict__.get("vocabulary_", {}).values())


def _label_sets_are_sound(binarizer: Any) -> bool:
    fitted = binarizer.__dict__
    labels, cached = fitted.get("classes_", ()), fitted.get("_cached_dict")
    return len(set(labels)) == len(labels) and _numbers_columns((cached or {}).values())


def _one_hot_is_sound(encoder: Any) -> bool:
    fitted = encoder.__dict__
    if not _was_fitted(encoder):
        return True
    categories = fitted["categories_"]
    none = [None] * len(categories)
    rare = maps = none
    if fitted["_infrequent_enabled"]:
        rare = fitted["_infrequent_indices"]
        maps = fitted["_default_to_infrequent_mappings"]
    dropped = fitted["_drop_idx_after_grouping"]
    dropped = none if dropped is None else dropped
    widths = fitted["_n_features_outs"]
    return all(
        _one_hot_column_is_sound(*column)
        for column in zip(categories, rare, maps, dropped, widths, strict=True)
    )


def _one_hot_column_is_sound(
    categories: Any, rare: Any, renumbered: Any, dropped: Any, width: Any
) -> bool:
    count = len(categories)
    if categories.dtype.kind not in "OUS":
        # Numbers are found by bisection, which can end past an unsorted list.
        later = categories[1:]
        if not np.all((categories[:-1] <= later) | (later != later)):
            return False
    if (rare is None) != (renumbered is None):
        return False
    if rare is not None:
        if len(renumbered) != count:
            return False
        count -= len(rare) - 1
        if not 0 <= renumbered.min() <= renumbered.max() < count:
            return False
    if dropped is not None:
        if not 0 <= dropped < count:
            return False
        count -= 1
    return bool(width == count)


def _one_against_rest_is_sound(model: Any) -> bool:
    """Off the multiclass path, a member's answer names rows by its position, so it
    must answer once for each row."""
    fitted = model.__dict__
    if not _was_fitted(model):
        return True
    return fitted["label_binarizer_"].y_type_ == "multiclass" or all(
        map(_answers_once, fitted["estimators_"])
    )


def _answers_once(member: Any) -> bool:
    if _is_a(member, "sklearn.pipeline", "Pipeline"):
        return _answers_once(member.steps[-1][1])
    fitted = member.__dict__
    if _is_a(member, "sklearn.multiclass", "_ConstantPredictor"):
        return np.size(fitted["y_"]) == 1
    weights = np.shape(fitted.get("coef_", ()))
    return (
        (len(weights) < 2 or weights[0] == 1)
        and np.size(fitted.get("intercept_", 0)) == 1
        and len(fitted.get("classes_", "01")) == 2
        and fitted.get("n_trees_per_iteration_", 1) == 1
    )


#: By module and name, so that no library is imported to be asked about.
SOUND_MODELS: dict[tuple[str, str], Callable[[Any], bool]] = {
    ("scipy.interpolate._bsplines", "BSpline"): _spline_is_sound,
    ("scipy.interpolate._bsplines", "_BSpline"): _spline_is_sound,
    ("sklearn.svm._base", "BaseLibSVM"): _support_vectors_are_sound,
    ("sklearn.neighbors._base", "NeighborsBase"): _neighbours_are_sound,
    ("sklearn.cluster._kmeans", "_BaseKMeans"): _k_means_is_sound,
    ("sklearn.cluster._bisect_k_means", "BisectingKMeans"): _bisecting_is_sound,
    **{
        (f"sklearn.{module}", kind): partial(_centres_are_sound, name=name)
        for module, kind, name in (
            ("cluster._birch", "Birch", "subcluster_centers_"),
            ("cluster._mean_shift", "MeanShift", "cluster_centers_"),
            (
                "cluster._affinity_propagation",
                "AffinityPropagation",
                "cluster_centers_",
            ),
            ("neighbors._nearest_centroid", "NearestCentroid", "centroids_"),
        )
    },
    ("sklearn.multiclass", "OutputCodeClassifier"): _code_book_is_sound,
    ("sklearn.multiclass", "OneVsRestClassifier"): _one_against_rest_is_sound,
    (
        "sklearn.covariance._empirical_covariance",
        "EmpiricalCovariance",
    ): _covariance_is_sound,
    ("sklearn.feature_extraction.text", "CountVectorizer"): _vocabulary_is_sound,
    (
        "sklearn.feature_extraction._dict_vectorizer",
        "DictVectorizer",
    ): _vocabulary_is_sound,
    ("sklearn.preprocessing._label", "MultiLabelBinarizer"): _label_sets_are_sound,
    ("sklearn.preprocessing._encoders", "OneHotEncoder"): _one_hot_is_sound,
}
