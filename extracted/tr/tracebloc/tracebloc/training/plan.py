"""TrainingPlan — plan-parameter state extracted from LinkModelDataset.

Part of SDK.3 (god-class decomposition). Holds the subset of
configuration that maps to "how the training run is executed":
epochs, cycles, optimizer, learning rate, seed, objective,
experiment name, validation split.

:class:`LinkModelDataset` composes one of these as ``self.__plan``
and delegates the matching public methods. The facade's
validation-error accumulator (``__print_error`` / ``__remove_error_method``)
is exposed via the two callbacks ``on_valid(method)`` and
``on_invalid(method, error)``; each setter passes its own public name as
the error key (RFC-0348 D.1).
"""

from __future__ import annotations

import logging
import math
from typing import Any, Callable, Dict, Mapping, cast

from termcolor import colored

from tracebloc.console.logger import say
from tracebloc.utils.constants import (
    ADAPTIVE,
    CAUSAL_LANGUAGE_MODELING,
    CONSTANT,
    CUSTOM,
    EMBEDDINGS,
    MASKED_LANGUAGE_MODELING,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    SEQ2SEQ,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    TYPE,
    VALUE,
)
from tracebloc.training.schedule import SINGLE_PASS_FRAMEWORKS, default_schedule
from tracebloc.training.subdataset import is_held
from tracebloc.utils.errors import format_exception


# Transformer text categories. Their models are (mostly pretrained) transformers,
# which SGD at 1e-3 barely moves; AdamW at 5e-5 is the standard fine-tuning
# setting. The engine builds the optimizer straight from the plan
# (tracebloc-engine core/frameworks/pytorch_adapter.py), so this default IS the
# training setting for a user who never calls optimizer()/learning_rate().
# No warmup: the engine has no per-step scheduler to warm up with.
_TEXT_CATEGORIES = (
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
)
_TEXT_DEFAULT_OPTIMIZER = "adamw"
_TEXT_DEFAULT_LEARNING_RATE = 5e-5
_DEFAULT_OPTIMIZER = "sgd"
_DEFAULT_LEARNING_RATE = 0.001

_PYTORCH_OPTIMIZERS = [
    "adam", "adamw", "rmsprop", "sgd", "adadelta", "adagrad", "adamax",
]
# Federated averaging strategies the user may select. Kept in lockstep with
# the averaging service (#74/#75) and the backend's AGGREGATION_STRATEGY_CHOICES.
_AGGREGATION_STRATEGIES = [
    "fedavg",
    "fedmedian",
    "fedtrimmedavg",
    "krum",
    "fedprox",
    "fedadam",
    "fedyogi",
    "fedadagrad",
]

# Hyperparameters each strategy accepts, by name. Mirrors the averaging-service
# strategy constructors (plus FedProx's client-side ``proximal_mu``). Names only
# — the averaging service owns range validation; here we reject typo'd/unknown
# names up front so a mis-set value isn't silently dropped downstream. Strategies
# absent from this map (fedavg, fedmedian) take no hyperparameters.
_AGGREGATION_HYPERPARAMETERS = {
    "fedtrimmedavg": {"beta"},
    "krum": {"num_byzantine", "num_clients_to_keep"},
    "fedprox": {"proximal_mu"},
    "fedadam": {"eta", "beta_1", "beta_2", "tau"},
    "fedyogi": {"eta", "beta_1", "beta_2", "tau"},
    "fedadagrad": {"eta", "beta_1", "beta_2", "tau"},
}

# Sanity ceilings for training-plan values. These guard against runaway
# configs (e.g. a fat-fingered epochs=100000 dispatching a job that never
# finishes); the lower bounds were already enforced, these add upper bounds.
MAX_EPOCHS = 1000
MAX_CYCLES = 100
# The platform stores the seed in a signed 32-bit column.
MAX_SEED = 2**31 - 1
# Experiment names are stored/displayed downstream; cap length and reject
# control characters (newlines/tabs) so they stay single-line and bounded.
MAX_NAME_LENGTH = 200


def _print_not_supported(parameter: str, framework: str) -> None:
    """Print the "parameter not supported on framework" banner in red."""
    text = f"The parameter {parameter} is not supported on {framework}\n"
    say(colored(text, "red"), "\n", level=logging.ERROR)


#: The floor on a dataset so large that one row per class rounds to 0.
_SMALLEST_SPLIT = 0.01


def _print_one_pass(parameter: str, asked: Any, framework: str) -> None:
    """Say that a one-pass framework keeps ``parameter`` at 1, unless 1 is what
    was asked: one fit is one pass, and the model's own iteration setting
    lengthens it."""
    if type(asked) is int and asked == 1:
        return
    say(
        colored(
            f"A {framework} model trains in one pass, so {parameter} stays 1. "
            "To train longer, raise the model's own iteration setting, "
            "such as max_iter.",
            "yellow",
        ),
        "\n",
        level=logging.WARNING,
    )


def _is_finite_number(value: object) -> bool:
    """An int or a float JSON can carry: no boolean, no NaN, no infinity."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and abs(value) < math.inf
    )


class TrainingPlan:
    """Plan-parameter state + validators for :class:`LinkModelDataset`.

    State attributes (read directly by the facade's HTTP-payload
    builders) are single-underscore prefixed. Method names on this
    class mirror the facade's public methods (``epochs``, ``cycles``,
    ...), and each passes that name to the accumulator as its key.
    """

    def __init__(
        self,
        framework: str,
        num_classes: int,
        data_per_edge: Mapping[str, int | str | None],
        batch_size: int,
        *,
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
        category: str | None = None,
    ) -> None:
        self._framework = framework
        self._category = category
        self._num_classes = num_classes
        self._data_per_edge = data_per_edge
        self._batch_size = batch_size
        self._on_valid = on_valid
        self._on_invalid = on_invalid

        # A single-pass framework starts at one cycle of one epoch, and the
        # `epochs()` / `cycles()` setters keep it there (`_print_one_pass`).
        self._cycles: int
        self._epochs: int
        self._cycles, self._epochs = default_schedule(framework, category)
        self._optimizer: str = self._default_optimizer()
        self._aggregation_strategy: str = "fedavg"
        self._aggregation_hyperparameters: Dict[str, Any] = {}
        self._learning_rate: Dict[str, Any] = self._default_learning_rate()
        self._seed: int = 0
        self._objective: str = ""
        self._name: str = "None"
        self._validation_split: float = self._default_validation_split()

    def reset(self) -> None:
        """Reset every plan field to its post-``__init__`` default."""
        self._cycles, self._epochs = default_schedule(self._framework, self._category)
        self._optimizer = self._default_optimizer()
        self._aggregation_strategy = "fedavg"
        self._aggregation_hyperparameters = {}
        self._learning_rate = self._default_learning_rate()
        self._seed = 0
        self._objective = ""
        self._name = "None"
        self._validation_split = self._default_validation_split()

    def _is_text_category(self) -> bool:
        return self._category in _TEXT_CATEGORIES

    def _default_optimizer(self) -> str:
        """``adamw`` for the transformer text categories, ``sgd`` otherwise."""
        if self._is_text_category():
            return _TEXT_DEFAULT_OPTIMIZER
        return _DEFAULT_OPTIMIZER

    def _default_learning_rate(self) -> Dict[str, Any]:
        """Constant 5e-5 for the transformer text categories, 1e-3 otherwise."""
        if self._is_text_category():
            return {TYPE: CONSTANT, VALUE: _TEXT_DEFAULT_LEARNING_RATE}
        return {TYPE: CONSTANT, VALUE: _DEFAULT_LEARNING_RATE}

    # --- Validators / setters (names mirror the facade's public methods) ----

    def batch_size(self, batch_size: int) -> bool:
        """Validate a run's batch size (RFC-0309 U-D9); True when it is taken."""
        if type(batch_size) is int and batch_size > 0:
            self._batch_size = batch_size
            self._on_valid("batch_size")
            return True
        self._on_invalid("batch_size", "batch_size:Invalid type or value must be positive integer\n")
        return False

    def epochs(self, epochs: int) -> None:
        if self._framework in SINGLE_PASS_FRAMEWORKS:
            _print_one_pass("epochs", epochs, self._framework)
            self._epochs = 1
            self._on_valid("epochs")
        elif type(epochs) == int and 0 < epochs <= MAX_EPOCHS:
            self._epochs = epochs
            self._on_valid("epochs")
        else:
            self._on_invalid("epochs", 
                "epochs:Invalid input type or value for epochs "
                f"(must be a positive integer <= {MAX_EPOCHS})\n"
            )

    def cycles(self, cycles: int) -> None:
        if self._framework in SINGLE_PASS_FRAMEWORKS:
            _print_one_pass("cycles", cycles, self._framework)
            self._cycles = 1
            self._on_valid("cycles")
        elif type(cycles) == int:
            if cycles <= 0:
                self._on_invalid("cycles", "cycles:cycle value cannot be negative or zero\n")
            elif cycles > MAX_CYCLES:
                self._on_invalid("cycles", 
                    f"cycles:cycle value cannot exceed {MAX_CYCLES}\n"
                )
            else:
                self._cycles = cycles
                self._on_valid("cycles")
        else:
            self._on_invalid("cycles", "cycles:Invalid input type\n")

    def seed(self, seed: object) -> None:
        # A non-negative integer RNG seed for reproducible runs. Previously
        # typed ``bool`` (and stored as a string), which rejected every
        # numeric seed — reproducibility was impossible. ``bool`` is a
        # subclass of ``int``, so reject it explicitly.
        if isinstance(seed, int) and not isinstance(seed, bool) and 0 <= seed <= MAX_SEED:
            self._seed = seed
            self._on_valid("seed")
        else:
            self._on_invalid("seed", 
                "seed:Invalid input — seed must be a non-negative integer "
                f"(at most {MAX_SEED})\n"
            )

    def experiment_name(self, name: str) -> None:
        if type(name) == str:
            trimmed = name.strip()
            if trimmed == "":
                self._on_invalid(
                    "experiment_name", "experiment_name:experiment name cannot be empty\n"
                )
            elif len(trimmed) > MAX_NAME_LENGTH:
                self._on_invalid("experiment_name", 
                    "experiment_name:experiment name cannot exceed "
                    f"{MAX_NAME_LENGTH} characters\n"
                )
            elif any(ord(c) < 32 for c in trimmed):
                self._on_invalid("experiment_name", 
                    "experiment_name:experiment name must not contain control "
                    "characters (e.g. newlines or tabs)\n"
                )
            else:
                self._name = trimmed
                # Without ``_on_valid()`` an earlier rejected call (empty /
                # too long / control chars) would leave eligibility false,
                # so a subsequent successful name would update _name but
                # never clear the error — start() would keep raising until
                # reset_training_plan(). Mirrors every other setter.
                self._on_valid("experiment_name")
        else:
            self._on_invalid("experiment_name", "experiment_name:experiment name must be a string\n")

    def objective(self, objective: str) -> None:
        if type(objective) == str:
            self._objective = objective
            self._on_valid("objective")
        else:
            self._on_invalid("objective", "objective:Please enter a string in objective\n")

    def _minimum_validation_split(self) -> float:
        """Lower bound ``validation_split`` accepts: one row per class on the smallest edge.

        An edge whose count is held (``is_held``) or empty sets no bound here:
        the engine counts the held rows, and an empty edge has no row to bound.
        """
        per_edge: Mapping[str, Any] = self._data_per_edge  # a held count is not a number
        counts = {e: n for e, n in per_edge.items() if not is_held(n) and int(n) > 0}
        if self._data_per_edge and not counts:
            return 0.1
        edge_min = min(counts, key=counts.__getitem__)
        images = int(counts[edge_min])
        floor = round(self._num_classes / images, 2)
        return min(max(floor, _SMALLEST_SPLIT), 0.5)

    def _default_validation_split(self) -> float:
        """At least 10%, so a small dataset keeps a usable validation set."""
        return min(max(self._minimum_validation_split(), 0.1), 0.5)

    def validation_split(self, validation_split: float) -> None:
        minimum = self._minimum_validation_split()
        if type(validation_split) == float and minimum <= validation_split <= 0.5:
            self._validation_split = validation_split
            self._on_valid("validation_split")
        else:
            self._on_invalid("validation_split", 
                f"validation_split:Invalid input type or value not in [{minimum}, 0.5]\n"
            )

    def optimizer(self, optimizer: str) -> None:
        try:
            _PYTORCH_OPTIMIZERS.index(optimizer)
            self._optimizer = optimizer
            self._on_valid("optimizer")
        except ValueError:  # not a supported optimizer
            self._on_invalid("optimizer", 
                f"optimizer:Please provide supported optimizers: \n{_PYTORCH_OPTIMIZERS}\n"
            )

    def aggregation_strategy(self, strategy: object, **hyperparameters: Any) -> None:
        # Normalize input to lowercase so ``FedAvg`` / ``FEDAVG`` / ``fedavg``
        # all resolve the same way.
        normalized = strategy.lower() if isinstance(strategy, str) else strategy
        if normalized not in _AGGREGATION_STRATEGIES:
            self._on_invalid("aggregation_strategy", 
                f"aggregation_strategy:Please provide a supported strategy: "
                f"{_AGGREGATION_STRATEGIES}\n"
            )
            return
        normalized = cast(str, normalized)  # one of the listed strategies

        allowed = _AGGREGATION_HYPERPARAMETERS.get(normalized, set())
        unexpected = set(hyperparameters) - allowed
        if unexpected:
            supported = (
                f"supported for {normalized!r}: {sorted(allowed)}"
                if allowed
                else f"{normalized!r} takes no hyperparameters"
            )
            self._on_invalid("aggregation_strategy", 
                f"aggregation_strategy:Unexpected hyperparameter(s) "
                f"{sorted(unexpected)}; {supported}.\n"
            )
            return

        bad_values = {
            k: v for k, v in hyperparameters.items() if not _is_finite_number(v)
        }
        if bad_values:
            self._on_invalid("aggregation_strategy", 
                "aggregation_strategy:Hyperparameter values must be numbers, "
                f"finite and not booleans; got {bad_values}.\n"
            )
            return

        self._aggregation_strategy = normalized
        # Store only the hyperparameters the user actually set; the averaging
        # service fills unset ones with its documented defaults.
        self._aggregation_hyperparameters = dict(hyperparameters)
        self._on_valid("aggregation_strategy")

    def learning_rate(self, learning_rate: object) -> None:
        # Guard the type before any key access. A bare value (e.g.
        # ``learning_rate(0.001)``) is a common mistake; without this it fell
        # through to the generic except below and surfaced the raw Python
        # error "'float' object is not subscriptable", which doesn't tell the
        # user the expected shape.
        if not isinstance(learning_rate, dict):
            self._on_invalid("learning_rate", 
                "learning_rate:must be a dict like "
                "{'type': 'constant', 'value': 0.001}\n"
            )
            return
        learning_rate = cast("dict[str, Any]", learning_rate)
        try:
            if learning_rate[TYPE] == CONSTANT:
                value = learning_rate[VALUE]
                # A boolean (numpy's too) compares like a number; NaN and infinity
                # have no JSON form, and ``start()`` sends this dict as JSON.
                is_bool = isinstance(value, bool) or getattr(value, "dtype", None) == "bool"
                if is_bool or value != value or value == math.inf:
                    self._on_invalid("learning_rate", 
                        "learning_rate:learning rate value must be a finite number\n"
                    )
                elif value > 0:
                    # A plain float (a numpy one is not JSON) in a copy, so a
                    # later change to the caller's dict cannot skip these checks.
                    self._learning_rate = {**learning_rate, VALUE: float(value)}
                    self._on_valid("learning_rate")
                elif value == 0:
                    self._on_invalid("learning_rate", 
                        "learning_rate:learning rate value cannot be zero\n"
                    )
                else:
                    self._on_invalid("learning_rate", 
                        "learning_rate:learning rate value cannot be negative\n"
                    )
            elif learning_rate[TYPE] in (ADAPTIVE, CUSTOM):
                # Not supported on PyTorch — keep the existing behaviour of
                # warning and proceeding with the default (constant) lr.
                _print_not_supported(
                    "learning_rate:Adaptive and Custom learning rate",
                    self._framework,
                )
                self._on_valid("learning_rate")
            else:
                # Unknown/typo'd type (not constant/adaptive/custom) — reject
                # instead of silently accepting it.
                self._on_invalid("learning_rate", 
                    "learning_rate:Invalid type — must be one of "
                    "'constant', 'adaptive', or 'custom'\n"
                )
        # A missing key, a value that does not compare with 0, an array's truth,
        # an integer too large for a float.
        except (KeyError, OverflowError, TypeError, ValueError) as e:
            self._on_invalid("learning_rate", 
                f"learning_rate:Input not as per given convention for learning_rate as got error {format_exception(e)}\n"
            )
