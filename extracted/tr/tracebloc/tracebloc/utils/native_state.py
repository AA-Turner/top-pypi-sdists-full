"""Checks what a model payload hands to compiled code that applies it unread.

State that does not hold together would end the process, so the restricted unpickler
asks here first and a damaged file ends in ``pickle.UnpicklingError``.

The training environment's own checks. tests/test_safe_unpickle_contract.py holds this
module equal to its source: change neither here first.
"""

# The source has its own typing style.
# pyright: basic, reportAttributeAccessIssue=false
from __future__ import annotations

import codecs
import copyreg
import math
import pickle
import sys
from collections.abc import Callable, Container
from functools import partial
from typing import Any

import numpy as np

from tracebloc.utils.native_models import SOUND_MODELS

# Built from a number or a ``range``, these reserve memory the payload never fills.
_CONTAINERS = (bytes, bytearray, list, tuple, dict, set, frozenset)
# Their subclasses (``np.bytes_``, pandas ``FrozenList``) take a size too.
_SIZED = (bytes, bytearray, list, np.void)
_EMPTY_ARRAY: Any = np.empty(0).__reduce__()[0]
_SCALAR: Any = np.float64(0).__reduce__()[0]
_RECONSTRUCTOR: Any = copyreg._reconstructor  # pyright: ignore
_ALIGNED_STRUCT = 0x80
#: Hashing a tuple or a slice hashes what it holds, with no limit of its own.
DEEPEST = 1000
_NESTS = (tuple, slice)
#: What reading state that does not hold together raises.
_UNREADABLE = (ArithmeticError, AttributeError, LookupError, TypeError, ValueError)
_Checks = dict[tuple[str, str], Callable[[Any], bool]]


class NativeState:
    """The checks for one payload, which the unpickler calls around each step."""

    def __init__(self) -> None:
        #: Void dtypes still waiting for their fields, by id.
        self._open: dict[int, Any] = {}
        #: Tuples and slices that hold others: how deep, and the object, whose id
        #: is taken for as long as it is kept here.
        self._depths: dict[int, tuple[int, Any]] = {}
        #: Trees made without the nodes they walk, by id, until their state comes.
        self._bare: dict[int, Any] = {}
        #: Models, whose parts can still change until the load ends.
        self._estimators: list[Any] = []

    def before_call(self, function: Any, args: Any) -> None:
        _refuse_unheld_size(function, args)
        if function is np.dtype:
            # A dtype pickles as its name. Another dtype here could still be open.
            _require(_is(args, tuple) and _is(args[0], (str, type)))
        elif function is _SCALAR:
            # numpy reads the Python objects of such a scalar out of an array
            # without looking at how many it holds.
            _require(_is(args[0], np.dtype) and not args[0].hasobject)
            # A field can be named by a numpy string, made while its dtype is open.
            _require(id(args[0]) not in self._open)
        elif function is not codecs.encode:  # how protocol 2 writes bytes
            self._require_none_open()

    def made(self, result: Any) -> None:
        """For every call's result and every tuple."""
        if _is(result, _NESTS):
            self._limit_nesting(result)
        elif _is(result, np.dtype) and _is_plain_void(result):
            self._open[id(result)] = result
        elif _named(result, _BARE_UNTIL_BUILT):
            self._bare[id(result)] = result
        else:
            _require_sound(result, _SOUND_WHEN_MADE)

    def before_build(self, target: Any, state: Any) -> Any:
        """The state to apply, which is ``state`` or numpy's own copy of it."""
        if _is(target, np.dtype):
            return self._dtype_state(target, state)
        self._require_none_open()
        if _is(target, np.ndarray):
            # Compiled code may already read an array that was filled before.
            _require(target.size == 0)
            _refuse_short_array(state)
        return state

    def after_build(self, target: Any) -> None:
        _require_sound(target, _SOUND)
        self._bare.pop(id(target), None)
        if _named(target, _SOUND_AT_THE_END):
            self._estimators.append(target)

    def finish(self) -> None:
        """For the whole payload, once nothing in it can change any more."""
        _require(not self._bare)
        for estimator in self._estimators:
            _require_sound(estimator, _SOUND_AT_THE_END)

    def _require_none_open(self) -> None:
        """Data read through a dtype must not change its meaning afterwards."""
        _require(not self._open)

    def _limit_nesting(self, outer: Any) -> None:
        parts = outer if _is(outer, tuple) else (outer.start, outer.stop, outer.step)
        inner = [
            self._depths.get(id(part), (1, None))[0]
            for part in parts
            if _is(part, _NESTS)
        ]
        if inner:
            depth = 1 + max(inner)
            _require(depth <= DEEPEST)
            self._depths[id(outer)] = depth, outer

    def _dtype_state(self, target: Any, state: Any) -> Any:
        """numpy's own state for the dtype that ``state`` describes, rebuilt through
        its constructor, which checks. Refused unless the payload says the same."""
        _require(_is(state, tuple) and len(state) in (8, 9))
        _, order, base, names, fields, size, _, flags = state[:8]
        is_open = self._open.pop(id(target), None) is not None
        try:
            if names is None and base is None:
                sound = _simple_dtype(target, order, state[8:])
            else:
                # Any other dtype may be in use already, by data of its old layout.
                _require(is_open)
                parts = [base] if names is None else [fields[name] for name in names]
                for part in parts:
                    _require(_is(part[0], np.dtype))
                    _require(id(part[0]) not in self._open)
                if names is None:
                    sound = np.dtype((base[0], base[1]))
                else:
                    sound = _struct_dtype(names, parts, size, flags)
            own = sound.__reduce__()[2]
            # numpy 1 wrote the flags as a signed byte.
            _require(bool(own[1:7] == state[1:7]) and own[7] == flags % 256)
        except _UNREADABLE:
            raise _damaged() from None
        if len(own) == 8 and len(state) == 9:
            _require(type(state[8]) is dict)
            return (4, *own[1:], state[8])
        return own


def _is(value: Any, kind: Any) -> bool:
    """``isinstance``, which leaves the value's static type at ``Any``."""
    return isinstance(value, kind)


def _damaged() -> pickle.UnpicklingError:
    return pickle.UnpicklingError("Damaged model payload")


def _require(holds: bool) -> None:
    if not holds:
        raise _damaged()


def _named(target: Any, names: Container[tuple[str, str]]) -> list[tuple[str, str]]:
    """The classes of ``target`` that ``names`` holds."""
    classes = [(cls.__module__, cls.__qualname__) for cls in type(target).__mro__]
    return [name for name in classes if name in names]


def _require_sound(target: Any, checks: _Checks) -> None:
    for name in _named(target, checks):
        try:
            holds = checks[name](target)
        except _UNREADABLE:
            holds = False
        _require(holds)


def _is_plain_void(dtype: Any) -> bool:
    return dtype.kind == "V" and dtype.names is None and dtype.subdtype is None


def _simple_dtype(target: Any, order: Any, extra: Any) -> Any:
    if target.kind in "mM":
        unit, *counts = extra[0][1]
        sound = np.dtype(target.str[1:3])
        if unit != b"generic":
            sound = np.dtype(f"{sound.str[1:]}[{int(counts[0])}{unit.decode()}]")
        sound = sound.newbyteorder(order)
        _require(sound.__reduce__()[2][8][1] == extra[0][1])
        return sound
    return target.newbyteorder(order)


def _struct_dtype(names: Any, parts: Any, size: Any, flags: Any) -> Any:
    # numpy adds these up in 32 bits, where a large offset wraps to a small one.
    _require(all(0 <= part[1] <= size - part[0].itemsize for part in parts))
    described: Any = {
        "names": list(names),
        "formats": [part[0] for part in parts],
        "offsets": [part[1] for part in parts],
        "titles": [part[2] if len(part) > 2 else None for part in parts],
        "itemsize": size,
    }
    return np.dtype(described, align=bool(flags & _ALIGNED_STRUCT))


def _refuse_unheld_size(function: Any, args: Any) -> None:
    """Refuses a call that reserves memory for a size the payload only claims. A
    fitted model makes these calls with the data itself, or for an empty array."""
    if function is _RECONSTRUCTOR:
        function, args = args[1], args[2:]
    held = type(args) is tuple
    if held and getattr(function, "__name__", None) == "_new_Index":
        # pandas calls the class named here, so it must be one of its indexes.
        index = sys.modules["pandas"].Index
        held = isinstance(args[0], type) and issubclass(args[0], index)
    elif held and function is np.void:
        # A second argument is a dtype, which sizes the value on its own.
        held = len(args) == 1 and type(args[0]) is bytes
    elif held and (
        any(function is container for container in _CONTAINERS)
        or (isinstance(function, type) and issubclass(function, _SIZED))
    ):
        held = not args or type(args[0]) in (str, *_CONTAINERS)
    elif held and function is _EMPTY_ARRAY:
        held = args[1] == (0,)
    elif held and function is _SCALAR:
        held = len(args) == 2
    elif isinstance(function, type) and issubclass(function, np.ndarray):
        held = args == ()
    if not held:
        raise pickle.UnpicklingError(
            "Refusing a model payload that reserves memory for data it does not hold"
        )


def _refuse_short_array(state: Any) -> None:
    """numpy reads past the end of a list (or a subclass) its shape says is longer."""
    if _is(state, tuple):
        shape: Any = next((part for part in state if _is(part, tuple)), ())
        size = math.prod(map(int, shape))  # numpy's own integers can wrap to 0
        lists = [len(part) for part in state if _is(part, list)]
        _require(min(shape, default=0) >= 0 and all(n == size for n in lists))


def _children_follow(parents: Any, left: Any, right: Any, count: int) -> bool:
    """Each child is a later node of the same tree, so that a walk down it ends."""
    return all(
        bool(np.all((parents < child[parents]) & (child[parents] < count)))
        for child in (left, right)
    )


def _decision_tree_is_sound(tree: Any) -> bool:
    count = tree.node_count
    if not count == tree.capacity >= 1 or not tree.value.size:
        return False
    parents = np.flatnonzero(tree.children_left != -1)
    feature = tree.feature[parents]
    return _children_follow(
        parents, tree.children_left, tree.children_right, count
    ) and bool(np.all((feature >= 0) & (feature < tree.n_features)))


def _histogram_tree_is_sound(tree: Any) -> bool:
    nodes = tree.nodes
    if nodes.ndim != 1 or not nodes.size:
        return False
    splits = nodes[nodes["is_leaf"] == 0]
    bitsets = splits["bitset_idx"][splits["is_categorical"] != 0]
    stored = min(len(tree.binned_left_cat_bitsets), len(tree.raw_left_cat_bitsets))
    return (
        _children_follow(
            np.flatnonzero(nodes["is_leaf"] == 0),
            nodes["left"],
            nodes["right"],
            nodes.size,
        )
        and bool(np.all(splits["feature_idx"] >= 0))
        and bool(np.all(bitsets < stored))
    )


def _neighbour_tree_is_sound(tree: Any, bounds_per_node: int) -> bool:
    state = tree.__getstate__()
    data, order, nodes, bounds = (np.asarray(part) for part in state[:4])
    count, metric, weight = state[6], state[11], state[12]
    rows, columns = data.shape
    metric._validate_data(data)
    if (
        not (rows and columns and count >= 1)
        or order.shape != (rows,)
        or nodes.shape != (count,)
        or bounds.shape != (bounds_per_node, count, columns)
        or (weight is not None and np.shape(weight) != (rows,))
        or not np.all((order >= 0) & (order < rows))
    ):
        return False
    start, end = nodes["idx_start"], nodes["idx_end"]
    if not np.all((start >= 0) & (start <= end) & (end <= rows)):
        return False
    # Nodes under a leaf were never filled in, so only those a query meets count.
    met = np.zeros(1, dtype=np.intp)
    while met.size:
        met = met[nodes["is_leaf"][met] == 0]
        met = np.concatenate([2 * met + 1, 2 * met + 2])
        if np.any(met >= count):
            return False
    return True


def _histogram_estimator_is_sound(estimator: Any) -> bool:
    columns = estimator.__dict__.get("n_features_in_")
    trees = [t for row in estimator.__dict__.get("_predictors", ()) for t in row]
    return all(
        bool(np.all(t.nodes["feature_idx"][t.nodes["is_leaf"] == 0] < columns))
        for t in trees
    )


def _tree_estimator_is_sound(estimator: Any) -> bool:
    """A walk reads the columns its tree names, out of a row as wide as the
    estimator says. An unfitted one has no tree."""
    fitted = estimator.__dict__
    return "tree_" not in fitted or bool(
        fitted["tree_"].n_features == fitted["n_features_in_"]
    )


def _forest_is_sound(forest: Any) -> bool:
    """A forest checks its input once, and then hands it to its trees unchecked."""
    fitted = forest.__dict__
    return all(
        bool(member.tree_.n_features == fitted["n_features_in_"])
        for member in fitted.get("estimators_", ())
    )


def _starting_columns(boosted: Any) -> int:
    """How wide a prediction is before its trees add to it. 0 for a start that
    contradicts itself."""
    fitted = boosted.__dict__
    start = fitted["init_"]
    if _is(start, str):  # "zero"
        return fitted["n_trees_per_iteration_"]
    many = bool(fitted["_loss"].is_multiclass)
    held = start.__dict__
    if _named(start, {("sklearn.dummy", "DummyRegressor")}):
        return int(not many and held["n_outputs_"] == 1)
    if _named(start, {("sklearn.dummy", "DummyClassifier")}):
        # Which of the three it reads depends on its strategy.
        count = held["n_classes_"]
        shapes = np.shape(held["class_prior_"]), np.shape(held["classes_"])
        if held["n_outputs_"] != 1 or shapes != ((count,), (count,)):
            return 0
    if not many:
        return 1
    count = len(start.classes_)  # a pipeline asks its last model for them
    if held.get("n_classes_", count) != count or not _weighs_each(start, count):
        return 0
    return count


def _weighs_each(model: Any, count: int) -> bool:
    """A linear model answers one column for each row of its weights, whatever
    classes it names."""
    if _named(model, {("sklearn.pipeline", "Pipeline")}):
        return _weighs_each(model.steps[-1][1], count)
    if _named(model, {("sklearn.feature_selection._rfe", "RFE")}):
        return _weighs_each(model.estimator_, count)
    weights = model.__dict__.get("coef_")
    return weights is None or len(weights) == count


def _boosted_trees_are_sound(estimator: Any) -> bool:
    fitted = estimator.__dict__
    if "estimators_" not in fitted:
        return True
    stages = fitted["estimators_"]
    # Each column of trees adds to its own column of the prediction, unchecked.
    outputs = stages.shape[1]
    sorts = _named(estimator, {("sklearn.ensemble._gb", "GradientBoostingClassifier")})
    classes = fitted["n_classes_"] if sorts else 1
    return bool(
        outputs == fitted["n_trees_per_iteration_"] == _starting_columns(estimator)
        and outputs == (classes if classes > 2 else 1)
    ) and all(
        bool(member.tree_.n_features == fitted["n_features_in_"])
        for member in stages.flat
    )


def _isolation_forest_is_sound(forest: Any) -> bool:
    """Each tree gets the columns drawn for it, or all of them."""
    fitted = forest.__dict__
    if "estimators_" not in fitted:
        return True
    drawn = zip(fitted["estimators_"], fitted["estimators_features_"], strict=True)
    return all(
        bool(member.tree_.n_features <= min(len(columns), fitted["n_features_in_"]))
        for member, columns in drawn
    )


def _codes_name(codes: Any, categories: Any) -> bool:
    """pandas takes a category by its code unchecked; -1 is a missing value."""
    codes = np.asarray(codes)
    return not codes.size or -1 <= codes.min() <= codes.max() < len(categories)


def _multi_index_is_sound(index: Any) -> bool:
    return len(index.codes) == len(index.levels) and all(
        map(_codes_name, index.codes, index.levels)
    )


def _compressed_matrix_is_sound(matrix: Any) -> bool:
    # scipy looks no further at a matrix whose rows end at or before 0.
    matrix.check_format(full_check=True)
    return bool(np.all(matrix.indptr[:-1] <= matrix.indptr[1:]))


def _coordinate_matrix_is_sound(matrix: Any) -> bool:
    return len(matrix.coords) == len(matrix.shape) and all(
        axis.shape == matrix.data.shape
        and (not axis.size or 0 <= axis.min() <= axis.max() < length)
        for axis, length in zip(matrix.coords, matrix.shape, strict=True)
    )


def _random_position_is_sound(generator: Any) -> bool:
    """numpy reads its buffer of random words at the position the state names."""
    # RandomState keeps its generator under one name, Generator under another.
    for name in ("_bit_generator", "bit_generator"):
        generator = getattr(generator, name, generator)
    state = generator.state
    if state["bit_generator"] == "MT19937":
        return 0 <= state["state"]["pos"] <= len(state["state"]["key"])
    if state["bit_generator"] == "Philox":
        return 0 <= state["buffer_pos"] <= len(state["buffer"])
    return True


#: What compiled code follows by index, and the check it gets once it has its state.
_SOUND: _Checks = {
    ("sklearn.tree._tree", "Tree"): _decision_tree_is_sound,
    (
        "sklearn.ensemble._hist_gradient_boosting.predictor",
        "TreePredictor",
    ): _histogram_tree_is_sound,
    **{
        (f"sklearn.neighbors.{module}", f"BinaryTree{bits}"): partial(
            _neighbour_tree_is_sound, bounds_per_node=bounds
        )
        for module, bounds in (("_kd_tree", 2), ("_ball_tree", 1))
        for bits in (64, 32)
    },
    ("pandas.core.arrays.categorical", "Categorical"): lambda values: _codes_name(
        values.codes, values.categories
    ),
    ("scipy.sparse._compressed", "_cs_matrix"): _compressed_matrix_is_sound,
    ("scipy.sparse._coo", "_coo_base"): _coordinate_matrix_is_sound,
    ("numpy.random.bit_generator", "BitGenerator"): _random_position_is_sound,
    ("numpy.random.mtrand", "RandomState"): _random_position_is_sound,
    ("numpy.random._generator", "Generator"): _random_position_is_sound,
}
#: The same for what is complete once it is made.
_SOUND_WHEN_MADE: _Checks = {
    ("pandas.core.indexes.multi", "MultiIndex"): _multi_index_is_sound,
}
#: Models, whose attributes compiled code trusts to agree with each other.
_SOUND_AT_THE_END: _Checks = {
    **SOUND_MODELS,
    ("sklearn.tree._classes", "BaseDecisionTree"): _tree_estimator_is_sound,
    ("sksurv.tree.tree", "SurvivalTree"): _tree_estimator_is_sound,
    ("sklearn.ensemble._forest", "BaseForest"): _forest_is_sound,
    ("sklearn.ensemble._gb", "BaseGradientBoosting"): _boosted_trees_are_sound,
    ("sklearn.ensemble._iforest", "IsolationForest"): _isolation_forest_is_sound,
    (
        "sklearn.ensemble._hist_gradient_boosting.gradient_boosting",
        "BaseHistGradientBoosting",
    ): _histogram_estimator_is_sound,
}
#: Made without the nodes they walk, which only their state brings.
_BARE_UNTIL_BUILT = {
    ("sklearn.tree._tree", "Tree"),
    *(
        (f"sklearn.neighbors.{m}", f"BinaryTree{b}")
        for m in ("_kd_tree", "_ball_tree")
        for b in (64, 32)
    ),
}
