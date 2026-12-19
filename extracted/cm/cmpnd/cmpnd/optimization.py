"""Client side of the optimize API: one optimization run per call.

The SDK talks to serve with ``X-API-Key``. Serve resolves LM credentials and
dispatches the run to an optimizer. The SDK never sends raw LM keys.

Flow per :func:`optimize_deployment` call, which ``cmpnd.Client.optimize_deployment``
makes:

1. Build the optimization bundle (``trainset.ndjson`` + ``valset.ndjson`` +
   ``metric.py``). The caller's deployment is the starting deployment.
2. POST ``data:"upload"`` to ``/optimize/{optimizer}`` to get an upload slot,
   PUT the bundle, then poll until the run settles. The run's best program
   becomes a child deployment of the starting deployment.

Returns that result :class:`~cmpnd.execution.DeployedProgram` directly. Its ``.score``
carries the run's best score.
"""

from __future__ import annotations

import contextlib
import importlib
import inspect
import io
import json
import logging
import math
import sys
import time
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

import httpx
from httpx import HTTPError

from cmpnd_ingest.endpoints import Endpoints

from . import (
    _deployments,
    _http,
    authored,
    configuration,
    credentials,
    deployment,
    execution,
    helpers,
    lm_settings,
    packaging,
    provider_failures,
    retry,
)
from . import labels as trace_labels
from .deployment_metadata import DeploymentMetadataError, DeploymentSignatureResponse

if TYPE_CHECKING:
    pass

logger = logging.getLogger("cmpnd.optimize")

# How long a 404 on the status poll is read as "the record hasn't caught up"
# rather than "there is no such optimization". The client is polling an id the
# server itself minted, so an immediately-fatal 404 throws away a healthy run
# over a read that raced its own write — but a 404 that persists is a real
# answer, and spending the whole transient budget on it only delays a failure
# the caller has to act on. The grace is bounded in elapsed seconds rather than
# polls so that a short poll interval can't spend it in milliseconds.
_MISSING_GRACE_SECONDS = 15.0

# Per-request HTTP timeout for every call this module makes. Named because the
# status poll also clips it against what is left of the caller's deadline, and
# the two have to be the same number to compare.
_HTTP_TIMEOUT_SECONDS = 30.0

# Cap on the connect phase of a status poll. httpx enforces a timeout per request
# *phase*, not cumulatively — a bare number is expanded to this same per-phase
# form with every phase set to it — so a poll handed what is left of the caller's
# deadline can spend that on connecting and then that again on reading, overrunning
# the deadline by a whole budget. There is no cumulative deadline to ask httpx for,
# so the overrun is bounded instead of eliminated: connect is the phase that can
# burn a full budget while achieving nothing, and capping it short makes the worst
# case this cap rather than the budget.
_CONNECT_TIMEOUT_SECONDS = 5.0


_OPTIMIZERS: frozenset[str] = frozenset({"gepa", "reanchor", "side_questions"})

# The optimizer names this platform used to accept and has retired. Their own set so
# that a caller naming one gets an answer rather than a correction: the message says
# what to run instead, where an unrecognized name gets the list of what it could have
# meant. Kept in step with serve's `retiredOptimizers`
# (serve/internal/deploymentsapi/optimize.go), which refuses the same names with the
# same account — raising here only spares the round trip and reaches a caller who
# hasn't uploaded a bundle yet.
_RETIRED_OPTIMIZERS: frozenset[str] = frozenset({"bootstrap_fewshot", "random_search"})


class OptimizeError(RuntimeError):
    """A client-actionable optimize failure: a 4xx from Rails/deploy.

    Raised when initiating a run returns an error status — e.g. 409 (metric-family
    mismatch), 422 (bad bundle), or 404 — carrying the
    server's structured ``error`` so the message is actionable rather than a
    raw stall.
    """

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        error_code: str | None = None,
        remedy: _http.Remedy | None = None,
        optimization_id: str | None = None,
        values: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        #: The machine-readable reason serve gave, such as ``not_completed``, when it gave one.
        self.error_code = error_code
        #: The values serve's message names, by name, such as ``optimization_id``. Empty when
        #: serve sent none.
        self.values: dict[str, Any] = values or {}
        #: The steps that clear a versioning refusal, such as ``program_unnamed``, when serve sent them.
        self.remedy = remedy
        #: The ``op_`` id of the run the error is about, once serve has accepted one. A
        #: caller who gave up waiting can still watch, pause, resume or cancel the run by it.
        self.optimization_id = optimization_id
        super().__init__(message)

    @classmethod
    def refused(cls, what: str, resp: httpx.Response) -> OptimizeError:
        """Serve's refusal of ``what``, with the code and remedy it sent."""
        body = _http._json_object(resp)
        code = body.get("error_code")
        return cls(
            f"failed to {what}: HTTP {resp.status_code}: {_error_detail(resp)}",
            status_code=resp.status_code,
            error_code=code if isinstance(code, str) else None,
            remedy=_http.Remedy.from_body(body),
            values=_http.refusal_values(body),
        )


class OptimizationPaused(OptimizeError):
    """Raised when the run a call waits for is paused.

    A paused run holds its search, spends nothing and waits for its user. Serve pauses
    a run its user asked to pause, and a run that stopped for a reason its user can
    fix, such as a provider key that is gone or refused, or a run that reached its
    ceiling. ``pause_reason`` names the reason and ``pause_detail`` carries its facts.
    Fix the cause, then resume the run with ``client.resume_optimization(id)`` or
    ``cmpnd optimizations resume <id>``.
    """

    def __init__(
        self,
        optimization_id: str,
        pause_reason: str | None,
        pause_detail: dict[str, Any] | None = None,
    ) -> None:
        #: Why serve paused the run, such as ``user``, ``provider_key_missing`` or ``ceiling_reached``.
        self.pause_reason = pause_reason
        #: The facts the reason carries, such as the provider's error or the run's last interruption.
        self.pause_detail = pause_detail or {}
        reason = pause_reason or "no reason given"
        detail = _pause_detail_sentence(self.pause_detail)
        if (cause := provider_failures.cause_message(self.pause_detail)) is not None:
            detail += f". {cause}"
        super().__init__(
            f"optimization {optimization_id} is paused ({reason}){detail}. It spends nothing until it is "
            f"resumed or cancelled. Fix the cause, then resume it with "
            f"`client.resume_optimization({optimization_id!r})` or `cmpnd optimizations resume {optimization_id}`.",
            error_code=pause_reason,
            optimization_id=optimization_id,
        )


def _pause_detail_sentence(detail: dict[str, Any]) -> str:
    """The detail a paused run's message quotes: the provider's error or the last interruption."""
    for key in ("error", "last_interruption"):
        value = detail.get(key)
        if isinstance(value, str) and value:
            return f": {value}"
    return ""


class OptimizeFailed(RuntimeError):
    """Raised when an optimization run transitions to ``status="failed"``.

    Carries the deploy stack's structured ``error`` (e.g. a bundle-validation
    message surfaced after the async upload path runs).
    """

    def __init__(self, error: str | None, optimization_id: str | None = None, cause: str | None = None) -> None:
        self.error = error
        self.optimization_id = optimization_id
        #: The cause serve names for the provider status behind the failure, or None.
        self.cause = cause
        detail = error or "no structured error returned by the server"
        if cause:
            detail += f". {cause}"
        if optimization_id:
            msg = f"Optimization {optimization_id} failed: {detail}"
        else:
            msg = f"Optimization failed: {detail}"
        super().__init__(msg)


def check_optimizer(optimizer: str) -> None:
    """Raise ValueError unless ``optimizer`` names an optimizer this platform runs.

    Public because the CLI validates its ``optimizer`` positional through it: one
    place decides which names are retired, so the CLI and this module cannot drift
    into telling a caller two different things.

    A retired name and an unrecognized one raise different messages on purpose. The
    first has an answer — run gepa — and the second has a correction; serve draws the
    same distinction on the same names, so a caller who bypasses this check hears the
    same thing from the server.
    """
    if optimizer in _RETIRED_OPTIMIZERS:
        raise ValueError(
            f"{optimizer!r} is retired. Choose one of {sorted(_OPTIMIZERS)}. "
            "Note that gepa needs a 5-arg feedback metric and a reflection_lm."
        )
    if optimizer not in _OPTIMIZERS:
        raise ValueError(f"unknown optimizer {optimizer!r}; choose one of {sorted(_OPTIMIZERS)}")


def _search_settings(
    optimizer: str,
    config: dict[str, Any],
    *,
    has_proposer: bool,
    max_metric_calls: int | None,
    auto: str | None,
    max_proposals: int | None,
    may_author_code: bool | None,
    seed: int,
) -> None:
    if optimizer == "gepa":
        _apply_budget(config, max_metric_calls=max_metric_calls, auto=auto, max_proposals=max_proposals)
        _check_gepa_settings(config)
        return

    for key, value in (("max_metric_calls", max_metric_calls), ("auto", auto), ("may_author_code", may_author_code)):
        if value is not None:
            raise ValueError(f"{optimizer} does not support {key}")
    if max_proposals is not None:
        if "max_proposals" in config:
            raise ValueError("max_proposals given both as an argument and in config")
        config["max_proposals"] = max_proposals
    allowed = {"lms"}
    if optimizer == "side_questions":
        allowed.update(
            {
                "max_proposals",
                "reflection_minibatch_size",
                "check_fraction",
                "n_folds",
                "max_questions",
                "C",
                "class_weight",
                "reflection_model",
                "reflection_sampling",
                "reflection_credential",
                "reflection_model_type",
                "seed",
            }
        )
    for key in config:
        if key not in allowed:
            raise ValueError(f"{optimizer} does not support {key}")
    if optimizer == "reanchor":
        if has_proposer or seed:
            raise ValueError("reanchor does not use a proposer or a seed")
        return

    model = config.get("reflection_model")
    if not isinstance(model, str) or not model.strip():
        if not has_proposer:
            raise ValueError("side_questions needs a proposer or reflection_lm")
        if any(
            k in config
            for k in ("reflection_model", "reflection_sampling", "reflection_credential", "reflection_model_type")
        ):
            raise ValueError("Give a reflection_model to use reflection settings")
    config.setdefault("max_proposals", 3)
    config.setdefault("reflection_minibatch_size", 60)
    config.setdefault("n_folds", 5)
    fraction = config.setdefault("check_fraction", 0.5)
    if type(fraction) not in (int, float) or not 0 <= fraction < 1:
        raise ValueError("check_fraction must be at least 0 and less than 1")
    for key in ("max_proposals", "reflection_minibatch_size", "n_folds", "max_questions"):
        if key == "max_questions" and config.get(key) is None:
            continue
        if type(config[key]) is not int or config[key] <= 0:
            raise ValueError(f"{key} must be a positive integer")
    penalty = config.get("C")
    if penalty is not None and (type(penalty) not in (int, float) or not math.isfinite(penalty) or penalty <= 0):
        raise ValueError("C must be a positive number")
    weights = config.get("class_weight")
    if weights is not None and weights != "balanced" and not isinstance(weights, dict):
        raise ValueError("class_weight must be 'balanced' or a map from class indices to weights")
    if isinstance(weights, dict):
        for index, weight in weights.items():
            if (
                type(index) not in (int, str)
                or not str(index).isascii()
                or not str(index).isdecimal()
                or type(weight) not in (int, float)
                or not math.isfinite(weight)
                or weight < 0
            ):
                raise ValueError("class_weight needs nonnegative class indices and weights")
    if "seed" in config and seed:
        raise ValueError("seed given both as an argument and in config")
    if type(config.get("seed", seed)) is not int:
        raise ValueError("seed must be an integer")


# The budget forms the hosted GEPA optimizer accepts, and the only ones
# (``optimizer/gepa/config.go``'s ``Config.Budget``). ``auto``'s values are GEPA's own.
# ``max_proposals`` counts reflections that return a candidate, accepted or rejected.
_BUDGET_KEYS = ("auto", "max_full_evals", "max_metric_calls", "max_proposals")
_AUTO_BUDGETS = ("light", "medium", "heavy")
# The one pair of terms a run may state: the run stops at whichever it reaches first.
_BUDGET_PAIR = {"max_proposals", "max_metric_calls"}


def _apply_budget(
    config: dict[str, Any],
    *,
    max_metric_calls: int | None,
    auto: str | None,
    max_proposals: int | None,
    config_budgets: bool = True,
) -> None:
    """Merge the budget arguments into ``config`` and refuse a run that has none.

    **A budget is mandatory, and this is the layer that should say so.** The workers
    refuse a request naming none rather than picking a number, deliberately: a run's
    spend is always something the caller asked for. But that refusal is raised inside
    the optimizer, four hops from the ``optimize_deployment()`` call, and it reaches the
    caller as a failed run rather than as a rejected argument. So the same answer is
    given here, before any network call — the treatment ``reflection_lm`` and the
    metric's arity already get.

    A run states one budget, or ``max_proposals`` with ``max_metric_calls``, which stops
    the run at whichever it reaches first. Any other pair is refused rather than ranked.
    GEPA's precedence (``auto`` over ``max_full_evals`` over ``max_metric_calls``) would
    silently drop the others, and a caller who set two disagreed with themselves about
    how much to spend; better to ask which they meant. Serve and the optimizer hold a
    run to the same rule.

    Each name may also arrive inside ``config``, since that is how the budget was
    reachable before it had parameters of its own; the parameters win nothing by
    fighting it, so a value in both places is the same "said it twice" refusal.

    ``config_budgets`` is false for a call that takes no ``config``, such as a
    continuation. Its refusals then name only the parameters.
    """
    for key, value in (("max_metric_calls", max_metric_calls), ("auto", auto), ("max_proposals", max_proposals)):
        if value is None:
            continue
        if key in config:
            raise ValueError(f"{key} given both as an argument and in config")
        config[key] = value

    if config.get("auto") is not None and config["auto"] not in _AUTO_BUDGETS:
        raise ValueError(f"unknown auto budget {config['auto']!r}; expected one of {list(_AUTO_BUDGETS)}")
    proposals = config.get("max_proposals")
    if proposals is not None and (isinstance(proposals, bool) or not isinstance(proposals, int) or proposals <= 0):
        raise ValueError(f"max_proposals is {proposals!r}; the budget in proposals is a whole number above zero")

    keys = _BUDGET_KEYS if config_budgets else tuple(key for key in _BUDGET_KEYS if key != "max_full_evals")
    named = [key for key in keys if config.get(key)]
    if len(named) > 1 and set(named) != _BUDGET_PAIR:
        raise ValueError(
            f"more than one budget given ({', '.join(named)}); pass exactly one of "
            f"{list(keys)}, or max_proposals with max_metric_calls, so the run spends what you asked for"
        )
    if not named:
        in_config = ', or config={"max_full_evals": N}' if config_budgets else ""
        raise ValueError(
            "a budget is required: pass max_proposals=N (the number of proposals, each one "
            "reflection that returns a new candidate, accepted or rejected), max_metric_calls=N "
            "(the metric-call ceiling, one call per rollout), or both to stop at whichever the "
            f"run reaches first, or auto={_AUTO_BUDGETS[0]!r}/{_AUTO_BUDGETS[1]!r}/"
            f"{_AUTO_BUDGETS[2]!r} (sized from the program and valset){in_config}. The "
            "optimizer will not choose one for you, so that a run's spend is always "
            "something you asked for"
        )


# dspy.GEPA's search settings a hosted run takes by their dspy.GEPA names, each defaulting
# to DSPy's value when ``config`` leaves it out (``docs/worker-api.yaml``, ``GepaConfig``).
_COMPONENT_SELECTORS = ("round_robin", "all")
# GEPA reads these three only for their truth, so any value is one of two.
_GEPA_FLAGS = ("skip_perfect_score", "use_merge", "add_format_failure_as_feedback")
# A max_merge_invocations no count of merges reaches, for a value such as float("inf").
_UNBOUNDED_MERGES = 2**31 - 1
# GEPA's default batch sampler, by the name ``gepa.optimize`` takes it. It is the one a
# hosted run samples every minibatch with.
_EPOCH_SHUFFLED = "epoch_shuffled"


def check_batch_sampler(sampler: object) -> None:
    """Refuse a ``batch_sampler`` other than GEPA's default, which a hosted run would ignore.

    A local ``dspy.GEPA`` takes ``gepa_kwargs={"batch_sampler": ...}``. A hosted run
    draws every minibatch with GEPA's ``"epoch_shuffled"`` sampler, so any other value
    would never run, and the run would say nothing about it.
    """
    if isinstance(sampler, str) and sampler == _EPOCH_SHUFFLED:
        return
    raise ValueError(
        f"An optimization on Cmpnd doesn't take a batch_sampler yet (got {sampler!r}). It "
        f"would sample its minibatches uniformly with GEPA's default {_EPOCH_SHUFFLED!r} and "
        "never call yours. Leave batch_sampler unset to run on Cmpnd, or keep your sampler "
        "by running the optimization locally with client.optimize_program."
    )


def _as_float(number: Any) -> float:
    """``number`` as a float, with an int too large for one as the infinity it compares like."""
    try:
        return float(number)
    except OverflowError:
        return math.inf if number > 0 else -math.inf


def _check_gepa_settings(config: dict[str, Any]) -> None:
    """Read ``config``'s dspy.GEPA settings as a local ``dspy.GEPA`` reads them.

    Hosted refuses nothing a local run accepts, and reads every value as DSPy 3.5 and
    GEPA 0.1.4 do, so this rewrites each setting into the value GEPA would act on:

    - ``skip_perfect_score``, ``use_merge`` and ``add_format_failure_as_feedback`` are read
      for their truth, so ``None`` is ``False``.
    - ``perfect_score`` is read only while ``skip_perfect_score`` is true, and
      ``max_merge_invocations`` only while ``use_merge`` is. Otherwise either leaves
      ``config`` whatever it holds.
    - ``max_merge_invocations`` caps a count of accepted merges with ``<``, so a number
      becomes the whole number that caps it the same way.
    - A non-finite ``perfect_score``, which JSON cannot carry, becomes the setting it
      means. GEPA skips a parent when ``all(s >= perfect_score ...)`` holds for its
      minibatch scores. No score reaches ``inf`` or ``nan``, so either is
      ``skip_perfect_score=False``. Every score reaches ``-inf``, and the kernel refuses
      a non-finite metric score, so the most negative finite float means the same.

    What a local run refuses or fails on, it is refused here, before any network call,
    with the error the local run raises: GEPA's own sentence for ``perfect_score=None``
    and an unknown selector name, and Python's for a value GEPA cannot compare or call.
    A selector object and a ``batch_sampler`` other than ``"epoch_shuffled"`` are the
    values a local run takes that a hosted run cannot, since they are code. A
    ``"epoch_shuffled"`` sampler is GEPA's default and leaves ``config``. Serve reads
    JSON the same way (``serve/internal/deploymentsapi/gepa_settings.go``).
    """
    if "batch_sampler" in config:
        check_batch_sampler(config["batch_sampler"])
        # GEPA's default is what the engine does anyway, and it takes no such key.
        del config["batch_sampler"]
    for key in _GEPA_FLAGS:
        if key in config:
            config[key] = bool(config[key])
    if "component_selector" in config:
        selector = config["component_selector"]
        if isinstance(selector, str):
            if selector not in _COMPONENT_SELECTORS:
                # GEPA's own refusal (gepa/api.py), which names the setting by its GEPA name.
                raise ValueError(
                    f"Unknown module_selector strategy: {selector}. Supported strategies: 'round_robin', 'all'"
                )
        elif callable(selector):
            raise ValueError(
                "component_selector must be 'round_robin' or 'all' for a hosted run: a selector object "
                "is code, and a hosted run takes dspy.GEPA's built-in selectors by name"
            )
        else:
            # GEPA calls whatever it was given at the first iteration.
            raise TypeError(f"'{type(selector).__name__}' object is not callable (component_selector={selector!r})")
    if "perfect_score" in config:
        score = config["perfect_score"]
        if not config.get("skip_perfect_score", True):
            del config["perfect_score"]
        elif score is None:
            # GEPA's own refusal (gepa/proposer/reflective_mutation/reflective_mutation.py).
            raise ValueError(
                "perfect_score must be provided when skip_perfect_score is True. "
                "If you do not have a perfect target score, set skip_perfect_score=False."
            )
        else:
            try:
                _ = 1.0 >= score  # GEPA compares each minibatch score against it
            except TypeError as e:
                raise TypeError(f"{e} (perfect_score={score!r})") from None
            score = _as_float(score)
            if math.isnan(score) or score == math.inf:
                config["skip_perfect_score"] = False
                del config["perfect_score"]
            else:
                config["perfect_score"] = max(score, -sys.float_info.max)
    if "max_merge_invocations" in config:
        merges = config["max_merge_invocations"]
        if not config.get("use_merge", True):
            del config["max_merge_invocations"]
            return
        try:
            _ = 0 < merges  # GEPA compares its accepted merges against it
        except TypeError as e:
            raise TypeError(f"{e} (max_merge_invocations={merges!r})") from None
        bound = _as_float(merges)
        if math.isnan(bound) or bound <= 0:
            config["max_merge_invocations"] = 0
        elif math.isinf(bound):
            config["max_merge_invocations"] = _UNBOUNDED_MERGES
        else:
            config["max_merge_invocations"] = min(math.ceil(bound), _UNBOUNDED_MERGES)


# The sampling parameters a caller may set on a model, and the vocabulary every
# layer between this call and a provider narrows to. Specified in
# ``docs/worker-protocol.md``; the copy that faces the provider is
# ``credentialed-egress``'s ``sampling`` (``internal/outbound/body.go``), and this one
# must never be TIGHTER than it — a key dropped here is one no later layer can pass on,
# which is the defect that made a caller's whole reflection LM dead code.
#
# It is an allow-list rather than a filter over the credential keys, applied at the
# point of extraction: ``dspy.LM.dump_state()`` reports reconstruction state, and
# naming what may travel is what keeps a field dspy adds next from travelling by
# default.
SAMPLING_KEYS = (
    "temperature",
    "max_tokens",
    "max_completion_tokens",
    "top_p",
    "top_k",
    "n",
    "stop",
    "presence_penalty",
    "frequency_penalty",
    "seed",
    "logprobs",
    "top_logprobs",
    "reasoning_effort",
    "response_format",
    "tools",
    "tool_choice",
    "parallel_tool_calls",
)


def _refuse_credential_on(lm: Any, model: str, subject: str) -> None:
    """Refuse an LM carrying a provider key, before any network call.

    A run spends only credentials the organization sealed, so a key set on an LM would
    be discarded without a word, and a caller who sets one holds a wrong model of where
    keys live. The run they are about to pay for is the expensive place to find that out.
    ``helpers.CREDENTIAL_LM_KWARGS`` names the fields, the same list ``cmpnd deploy``'s
    import check and the span callback read. An ``api_base`` passes: it is not sent, and
    a hosted call goes to the credential's address. An LM wrapped in
    :class:`~cmpnd.lm_configuration.HostedLM` skips this check: the wrapper says the key
    is for laptop runs, and nothing reads it from the wrapped LM.

    **The live ``kwargs`` and not ``dump_state()``**: dspy's own ``dump_state`` documents
    itself as excluding API keys, so a check reading the state would pass every LM that
    actually holds one, which is precisely the case worth refusing.
    """
    named = helpers.credential_fields(getattr(lm, "kwargs", None))
    if not named:
        return
    raise ValueError(
        f"{subject} must not carry {', '.join(named)}: a run spends only provider keys your "
        "organization added, so a key set here is discarded, not spent. Add the key once, "
        "then name the provider in the call:\n"
        f"    cmpnd providers add NAME --type {model.split('/', 1)[0]}\n"
        "    provider=client.get_provider(NAME)\n"
        "To use the same LM for laptop runs, keep its key and pass it as cmpnd.HostedLM(lm), which "
        "leaves the key on this machine."
    )


def _reflection_config(config: dict[str, Any], reflection_lm: Any) -> None:
    """Merge a caller's reflection LM into ``config``, as the keys the wire carries.

    Separate keys, because the layers want different facts. ``reflection_model`` is the
    target model name — serve establishes the run's reflection credential from that
    string and mints a role-scoped grant against it. Sampling goes beside it under
    ``reflection_sampling``, read only by the optimizer, because serve has no
    business knowing what a reflection turn asks a provider for. ``reflection_model_type``
    is a ``model_type`` the LM states other than its DSPy's default
    (:func:`cmpnd.lm_configuration.reflection_model_type`): the kernel builds the
    reflection model's ``dspy.LM`` with it, and serve checks a ``chat`` one's credential
    for Chat Completions.

    A bare string is still a model name with no sampling of its own, so the cheap path
    stays cheap — and it is the one way left to set sampling through ``config``, which is
    why a string beside ``config["reflection_sampling"]`` stays legal. An LM object is
    read by ``.model`` and ``.dump_state()`` rather than by ``isinstance``: this module
    never imports dspy at module scope, and duck-typing is the treatment
    :meth:`cmpnd.optimizers.TrackedGEPA._get_reflection_model_name` already gives the
    same object.

    **An LM object beside ``config["reflection_sampling"]`` is refused**, the same "said
    it twice" refusal :func:`_apply_budget` makes of the budget. An LM is itself a
    statement about sampling, including when it makes none — so the two disagree about
    which model's settings the run should carry, and either answer is one the caller did
    not ask for. Dropping the ``config`` entry would be this surface's own defect
    committed against the other parameter.
    """
    if reflection_lm is None:
        return
    from .lm_configuration import CHAT_COMPLETIONS, HostedLM, lm_binding, reflection_model_type

    if isinstance(reflection_lm, HostedLM) and "reflection_credential" in config:
        if reflection_lm.credential_name is not None:
            raise ValueError(
                "reflection_credential given in config alongside a cmpnd.HostedLM for reflection_lm: these are "
                "two answers to which credential reflection spends. Keep the one on the HostedLM."
            )
    inner = reflection_lm.lm if isinstance(reflection_lm, HostedLM) else reflection_lm
    for key, what in (("reflection_sampling", "sampling"), ("reflection_model_type", "model_type")):
        if not isinstance(inner, str) and key in config:
            raise ValueError(
                f"{key} given in config alongside an LM for reflection_lm: the "
                f"LM carries its own {what}, so these are two answers to one question. Set "
                f"the {what} on the LM, or pass the model name as a string and keep the "
                "config entry."
            )
    entry = lm_binding(reflection_lm, "reflection_lm", sampling_keys=SAMPLING_KEYS)
    model_type = reflection_model_type(reflection_lm)
    if entry["protocol"] != CHAT_COMPLETIONS:
        raise ValueError(
            f"reflection_lm is the chat model that proposes instructions, and {entry['model']!r} is a System One "
            "model, which answers questions about a state instead. Pass a chat dspy.LM, or "
            "cmpnd.HostedLM(lm, provider=...) to name the provider it spends; a System One model "
            "belongs in lms=."
        )
    if not isinstance(reflection_lm, HostedLM) and not isinstance(inner, str):
        _refuse_credential_on(inner, entry["model"], "reflection_lm")
    config["reflection_model"] = entry["model"]
    if "credential" in entry:
        config["reflection_credential"] = entry["credential"]
    if "sampling" in entry:
        config["reflection_sampling"] = entry["sampling"]
    if model_type is not None:
        config["reflection_model_type"] = model_type


# The one binding name the platform reserves: the program's own model, which every
# predictor with no LM of its own takes and which the whole call runs under. It comes from
# the deployment rather than from a request, so a run cannot declare it.
#
# **Both this layer and the server refuse a caller who names it, deliberately.** The server
# has to, because a hand-written request reaches it without passing through here; this
# layer does too, because it is the cheap place — a corrected line now against a rejected
# dispatch after the bundle has been built and uploaded. Neither refusal is redundant with
# the other and neither may be dropped in favour of it.
DEFAULT_LM_BINDING = "default-lm"

# Names the platform fills itself: the program's model, a run's reflection model and an
# eval's recorded default judge. A caller's binding never takes one.
RESERVED_LM_BINDINGS = (DEFAULT_LM_BINDING, "reflection-lm", "judge-lm")


def _lms_config(config: dict[str, Any], lms: Any) -> None:
    """Merge the run's named LMs into ``config["lms"]``, as the wire's declaration shape.

    One entry per name: ``{"model": …, "sampling": {…}}``, the caller's half of an LM
    binding and deliberately only that half. There is no token and no endpoint in it,
    because the authority a binding spends and the destination it is spent at are the
    dispatch's to resolve from the org's credential — which is what stops a caller pointing
    a binding at a destination of its own.

    **This is the general surface for anything that is not a predictor of the program and
    wants its own model**, rather than a parameter per use we can think of today. The
    metric is the case that wants it now: a metric is user code, it reaches a model the same
    way a program's predictors do, and a judge that wants a stronger model than the student
    has nowhere else to say so — so it is served the student's answer, scored, and nothing
    records the substitution. ``reflection_lm`` stays its own parameter because reflection
    is the platform's own turn rather than user code's.

    Each LM is read exactly as ``reflection_lm`` is — ``.model`` for the target,
    ``dump_state()`` filtered through :data:`SAMPLING_KEYS` for the sampling, and a
    credential on it refused before any network call — because they are the same object
    doing the same job, and a second reading of it is how the two start disagreeing about
    what a caller may set. A bare model name is that LM with no sampling of its own, so the
    cheap path stays cheap here too.

    ``lms`` is untyped here where :func:`optimize` annotates it, because this is the layer
    that answers what a caller actually passed: an SDK user runs no typechecker of ours,
    so the shape checks below are the ones that fire.

    **A name is declared exactly as it is written, and a padded one is refused rather than
    corrected.** Every layer below this one trims — serve's `lmBindingSet`, the optimizer's,
    and both workers' — so a binding declared as ``" critic"`` would be resolved, granted,
    minted for and served consistently under ``"critic"``, and the only thing left wrong
    would be the author's own ``lms[" critic"]`` in the metric, raising mid-run against a
    set whose entries look identical to what they typed. Trimming it here would agree with
    the wire and keep that mismatch; naming it here is the corrected line before the bundle
    is built, which is the whole cost the binding design exists to avoid.
    """
    if lms is None:
        return
    if not isinstance(lms, dict):
        raise ValueError(f"lms must be a mapping of name -> LM (got {type(lms).__name__})")
    if "lms" in config:
        # The same "said it twice" refusal :func:`_apply_budget` makes of the budget, and
        # for its reason: the two are answers to one question and picking either silently
        # is a run the caller did not ask for.
        raise ValueError("lms given both as an argument and in config")
    if not lms:
        # Nothing declared is nothing on the wire. An empty map would reach the dispatch as
        # a declaration and be projected into a grant and a token list of no members, which
        # is a run that says something it did not mean.
        return

    declared: dict[str, Any] = {}
    for name, lm in lms.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"an LM binding's name must be a non-empty string (got {name!r})")
        if name != name.strip():
            raise ValueError(
                f"the LM binding name {name!r} is padded with whitespace, and every layer "
                f"below this one trims it — so the run would deploy, dispatch and roll out "
                f"under {name.strip()!r}, and a metric written to match, asking for "
                f"lms[{name!r}], would raise mid-run against a set whose entries look "
                f"identical to what you typed. Declare it as {name.strip()!r}"
            )
        if name == DEFAULT_LM_BINDING:
            raise ValueError(
                f"{DEFAULT_LM_BINDING!r} is the name the platform reserves for the program's own "
                "model, which comes from the deployment rather than from a run. Name this "
                "binding something else — every other name is yours, and it is the name your "
                "metric selects it by."
            )
        if name in RESERVED_LM_BINDINGS:
            raise ValueError(
                f"{name!r} is a name the platform reserves for its own binding. Name this "
                "binding something else; every other name is yours, and it is the name your "
                "metric selects it by."
            )
        from .lm_configuration import HostedLM, lm_binding, refuse_stated_model_type

        subject = f"lms[{name!r}]"
        entry = lm_binding(lm, subject, sampling_keys=SAMPLING_KEYS)
        refuse_stated_model_type(lm, subject)
        if not isinstance(lm, HostedLM) and not isinstance(lm, str):
            _refuse_credential_on(lm, entry["model"], subject)
        declared[name] = entry
    config["lms"] = declared


def _lm_credentials_config(config: dict[str, Any], lm_credentials: Any) -> None:
    """Name the credential each of the run's declared LM bindings spends.

    An authored file declares its ``lms`` and cannot name a credential for one, because
    the kernel that imports it again reaches no platform to look one up. So the call that
    starts the run names it, by binding name, and the entry gains the ``credential`` field
    that ``cmpnd.HostedLM(lm, provider=)`` and ``cmpnd.SystemOne(model, provider=)``
    give it in a live-object call. The wire shape is the same either way.

    Each binding must be one the run declares, and must not already name a credential:
    a second credential for one binding is two answers to one question, the refusal
    :func:`_reflection_config` makes of ``reflection_credential``. The program's own
    model spends the run's ``provider=``, so ``default-lm`` is refused here.

    ``config["lms"]`` is replaced rather than edited, because it may be the dict the
    import child reported, which the caller's prepared file still holds.
    """
    if not lm_credentials:
        return
    if not isinstance(lm_credentials, dict):
        raise ValueError(f"lm_credentials must map binding names to credentials (got {type(lm_credentials).__name__})")
    declared: dict[str, Any] = config.get("lms") or {}
    named: dict[str, str] = {}
    for binding, credential in lm_credentials.items():
        if binding == DEFAULT_LM_BINDING:
            raise ValueError(
                f"{DEFAULT_LM_BINDING!r} is the program's own model, and it spends the run's credential. "
                "Name that credential for the run instead of for a binding."
            )
        name = credentials.name_of(credential, f"lm_credentials[{binding!r}]")
        if name is None:
            continue
        if binding not in declared:
            if not declared:
                raise ValueError(
                    f"a credential is named for the LM binding {binding!r}, and the optimize file binds no "
                    "`lms`, so the run has no binding to spend it."
                )
            raise ValueError(
                f"a credential is named for the LM binding {binding!r}, and the optimize file's `lms` binds no "
                f"such name. It binds {', '.join(repr(each) for each in sorted(declared))}."
            )
        existing = declared[binding].get("credential")
        if existing is not None:
            raise ValueError(
                f"the LM binding {binding!r} already names the credential {existing!r}, and a second one was "
                f"named for it: these are two answers to which credential it spends. Keep one."
            )
        named[binding] = name
    if named:
        config["lms"] = {
            binding: {**entry, "credential": named[binding]} if binding in named else entry
            for binding, entry in declared.items()
        }


def _check_metric_call(metric: Callable[..., Any], *, root: Path | None = None, optimizer: str = "gepa") -> None:
    """Check a gepa metric against the kernel's call, before any network call.

    The kernel calls a metric as ``dspy.GEPA`` does, with (gold, pred, trace, pred_name,
    pred_trace) positionally, so DSPy's own check covers the five. The kernel adds ``lms``
    by keyword when the metric declares it, which DSPy never passes, so a metric that
    declares ``lms`` must also take it by keyword after the five.

    A refusal keeps DSPy's words and then names the metric (:func:`_metric_named`), so
    the author finds the function to fix without reading this module's frames. ``root``
    is the directory the metric's file was staged under, and its path is shown relative
    to it.
    """
    if optimizer != "gepa":
        signature = inspect.signature(metric)
        named = {"lms": None} if "lms" in signature.parameters else {}
        try:
            signature.bind(None, None, **named)
        except TypeError:
            pass  # The runtime also accepts GEPA feedback metrics.
        else:
            return
    try:
        _check_metric_arity(metric)
    except TypeError as refused:
        raise TypeError(f"{refused} {_metric_named(metric, root)}") from refused.__cause__
    signature = inspect.signature(metric)
    if "lms" not in signature.parameters:
        return
    try:
        signature.bind(None, None, None, None, None, lms=None)
    except TypeError as exc:
        raise ValueError(
            "the metric cannot be called by the kernel: it passes (gold, pred, trace, pred_name, pred_trace) "
            "positionally, as dspy.GEPA does, and lms by keyword. Declare lms after those five, with a "
            f"default: {exc}. {_metric_named(metric, root)}"
        ) from exc


def _metric_named(metric: object, root: Path | None) -> str:
    """A sentence naming a refused metric: its qualified name, signature, file and line.

    A callable object is named by its class, whose ``__call__`` is what gets called. A
    file under ``root`` is shown relative to it, as the author's project lays it out.
    """
    if not callable(metric):
        return f"The refused metric is a {type(metric).__name__}, not a callable."
    target: Any = metric if inspect.isroutine(metric) or inspect.isclass(metric) else type(metric)
    name = f"{getattr(target, '__module__', '?')}.{getattr(target, '__qualname__', repr(target))}"
    try:
        name += str(inspect.signature(metric))
    except (TypeError, ValueError):
        pass
    try:
        file = inspect.getsourcefile(target)
        line = inspect.getsourcelines(target)[1]
    except (OSError, TypeError):
        return f"The refused metric is {name}."
    if file is None:
        return f"The refused metric is {name}."
    shown = file
    if root is not None:
        with contextlib.suppress(ValueError):
            shown = str(Path(file).resolve().relative_to(root.resolve()))
    return f"The refused metric is {name} at {shown}:{line}."


def _check_metric_arity(metric: Callable[..., Any]) -> None:
    """Check a gepa metric exactly as ``dspy.GEPA`` does, before any network call.

    A close port of DSPy 3.5's own check (``dspy/teleprompt/gepa/gepa.py``, ``GEPA.__init__``;
    see ``LINEAGE.md`` beside this package):
    the metric's signature must bind five positional ``None`` arguments, and the same
    ``TypeError`` with the same message reports a metric that cannot. Hosted gepa refuses
    nothing a local ``dspy.GEPA`` accepts, so a ``*args`` metric passes, and a metric
    that returns a bare score runs with the feedback DSPy derives from the score. A metric
    that also declares ``lms`` passes when ``lms`` has a default, since the kernel passes
    it by keyword and DSPy binds only the five.
    """
    try:
        inspect.signature(metric).bind(None, None, None, None, None)
    except TypeError as e:
        raise TypeError(
            "GEPA metric must accept five arguments: (gold, pred, trace, pred_name, pred_trace). "
            "See https://dspy.ai/api/optimizers/GEPA for details."
        ) from e


#: What a proposer is called with: the candidate being improved, the records GEPA grouped
#: for reflection, and the components this turn may rewrite. A proposer that wants a model
#: adds a fifth parameter, ``lms``, and is handed the run's named LMs by name — the
#: mechanism the metric's own ``lms`` parameter uses, and for the same reason.
_PROPOSER_ARGUMENTS = ("candidate", "reflective_dataset", "components")


#: Where a declared DSPy ``InstructionProposer`` travels in the optimization bundle: its
#: settings as a JSON object, ``InstructionProposerSettings`` in ``docs/worker-api.yaml``.
INSTRUCTION_PROPOSER_MEMBER = "instruction_proposer.json"

#: Where a generated ``proposer.py`` states its entrypoint for the optimizer, which runs no
#: Python and so never reads the file's ``__cmpnd_proposer__`` marker: a JSON object
#: ``{"proposer_entrypoint": "<name>"}``, the key an authored manifest uses.
PROPOSER_ENTRYPOINT_MEMBER = "proposer.json"


def instruction_proposer_settings(proposer: object) -> dict[str, Any] | None:
    """A DSPy ``InstructionProposer``'s settings as plain values, or None for any other proposer.

    The instance itself never travels: the kernel builds its own ``InstructionProposer``
    from these values, so what crosses is data and nothing is pickled. A setting left
    unset is absent, never null. Each skill travels
    as the name, description and content DSPy's skill loader already read, so a skill
    given as a path is read here, on the machine that has the file.

    An ``adapter`` other than DSPy's default ``JSONAdapter()`` is refused: an adapter is
    code, and the kernel can build only the default.
    """
    try:
        import dspy

        # Read off the module rather than imported by name: DSPy releases before 3.4.1 have
        # no InstructionProposer, and their users cannot have built one.
        module = importlib.import_module("dspy.teleprompt.gepa.instruction_proposal")
    except ImportError:
        return None
    proposer_class: type[Any] | None = getattr(module, "InstructionProposer", None)
    if proposer_class is None or not isinstance(proposer, proposer_class):
        return None
    instance: Any = proposer
    adapter = getattr(instance, "adapter", None)
    if type(adapter) is not dspy.JSONAdapter or vars(adapter) != vars(dspy.JSONAdapter()):
        raise ValueError(
            f"this InstructionProposer was built with adapter={adapter!r}, and a hosted run builds its "
            "InstructionProposer with DSPy's default JSONAdapter(): an adapter is code, and only the "
            "proposer's settings travel to the sandbox. Drop the adapter argument, or write a proposer "
            "function that uses your adapter."
        )
    # A setting the author left unset is left out, as `InstructionProposerSettings` in the
    # worker contract spells "unset": its members are strings and numbers, never null.
    settings: dict[str, Any] = {
        name: value
        for name in ("additional_instructions", "base_instructions", "max_chars")
        if (value := getattr(instance, name)) is not None
    }
    settings["truncate_history_outputs"] = instance.truncate_history_outputs
    settings["skills"] = [
        {"name": skill.name, "content": skill.content}
        | ({"description": skill.description} if skill.description is not None else {})
        for skill in instance.skills
    ]
    return settings


def _check_proposer(proposer: object, *, optimizer: str = "gepa") -> None:
    """Refuse a proposer the sandbox could not call, plus one the package cannot name.

    A DSPy ``InstructionProposer`` instance travels as its settings, so its only check is
    the one :func:`instruction_proposer_settings` makes.

    The name rule is the PACKAGED path's: the generated file declares its entrypoint in
    the file, so a lambda names nothing a module can bind. An authored proposer is named
    by its bundle's manifest instead, so that path calls [_check_proposer_call] directly
    and a lambda bound to `proposer` is a proposer like any other.
    """
    if instruction_proposer_settings(proposer) is not None:
        if optimizer != "gepa":
            raise ValueError(f"{optimizer} does not support GEPA's InstructionProposer")
        return
    if not callable(proposer):
        raise ValueError(f"proposer must be a callable, and this one is a {type(proposer).__name__}")
    name = getattr(proposer, "__name__", "")
    if not name.isidentifier():
        # A lambda, or anything else with no name a module can bind. The packaged file
        # declares its entrypoint by name — that is how the sandbox finds it without
        # guessing — and `<lambda>` names nothing, so what would ship is a file whose
        # marker cannot be resolved.
        raise ValueError(
            "proposer must be a module-level function with a name: the packaged file declares "
            f"its entrypoint by name and {name or type(proposer).__name__!r} is not one, so a "
            "lambda cannot be run in the sandbox even though its text can be recovered"
        )
    _check_proposer_call(proposer, optimizer=optimizer)


def _check_proposer_call(proposer: object, *, optimizer: str = "gepa") -> None:
    """Refuse, before any network call, a proposer the sandbox could not call.

    A proposer runs in a fresh kernel from its own recovered source, and it is called with
    three positional arguments and an optional ``lms`` keyword. So a signature that cannot
    take that call fails on the first proposal of the first iteration — which now ends the
    run rather than being swallowed, but still after a deploy, an upload and a round of
    rollouts. One corrected line here costs none of that.

    **What is checked is arity and nothing else**, which is all a signature can tell:
    whether the returned mapping is component-name-to-text is knowable only by the process
    that calls the proposer, and the sandbox checks it there — a proposal naming a component
    this turn may not rewrite, or whose text is not a string, is refused naming it.

    A ``*args`` proposer is accepted for the reason a ``*args`` metric is: the signature
    says nothing, so refusing it would refuse every correct one along with the incorrect
    ones. It needs no warning of its own — a proposer that mishandles its arguments raises
    inside the sandbox, and a run whose proposals all fail stops and says so.
    """
    if not callable(proposer):
        raise ValueError(f"proposer must be a callable, and this one is a {type(proposer).__name__}")
    try:
        signature = inspect.signature(proposer)
    except (TypeError, ValueError):
        raise ValueError(
            "proposer must be an introspectable callable; could not read the signature of "
            f"{getattr(proposer, '__name__', proposer)!r}"
        ) from None
    if optimizer == "side_questions":
        named = {"lms": None} if "lms" in signature.parameters else {}
        try:
            signature.bind(None, None, None, None, None, task_context="", **named)
        except TypeError as exc:
            raise ValueError(
                "side_questions calls proposer(original, current, weights, examples, max_questions, "
                f"task_context=...) and passes lms by name if declared. Check the signature. {exc}"
            ) from exc
        return
    parameters = list(signature.parameters.values())
    absorbs_positionally = any(p.kind == p.VAR_POSITIONAL for p in parameters)
    positional = [p for p in parameters if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    wanted = ", ".join(_PROPOSER_ARGUMENTS)
    if not absorbs_positionally and len(positional) < len(_PROPOSER_ARGUMENTS):
        # Kept as its own answer because it is the mistake worth naming precisely: the
        # author wrote a proposer that takes fewer arguments than a turn hands over, and
        # "too many positional arguments" — which is what simulating the call below would
        # say about it — describes the call rather than the signature.
        raise ValueError(
            f"a proposer is called with ({wanted}) and this one declares "
            f"{len(positional)} positional parameter(s); a proposal turn is handed all three, "
            "and a proposer that wants a model of its own adds an `lms=None` parameter"
        )
    # THE CALL IS SIMULATED, NOT DESCRIBED. What the kernel does is one line
    # (`kernel_app.py`: three positional arguments, plus `lms=` when the name appears in
    # the signature), and every attempt to restate that as a list of rules about parameter
    # kinds has missed a case — a required parameter in front of `*args`, a keyword-only
    # one behind it, an `lms` declared positional-only or inside the three, each of which
    # is a `TypeError` on the first turn after a deploy and a round of rollouts have been
    # paid for. `bind` answers the only question worth asking, and it cannot drift from
    # the kernel because it is the kernel's own call.
    try:
        signature.bind(
            *(None,) * len(_PROPOSER_ARGUMENTS),
            **({"lms": None} if "lms" in signature.parameters else {}),
        )
    except TypeError as exc:
        raise ValueError(
            f"a proposer is called as propose({wanted}), plus `lms=` when it names one, and "
            f"this signature cannot take that call: {exc}. Everything past those three is "
            "filled by name or not at all, so it needs a default — or `lms`, which the "
            "sandbox supplies by name and so cannot be positional-only or one of the three"
        ) from None


def _split_rows(
    rows: list[Any],
    name: str,
    input_fields: list[str] | None,
    *,
    argument: bool = True,
) -> list[dict[str, dict[str, Any]]]:
    """Each row as ``{"inputs": {...}, "labels": {...}}``, split where the user states it.

    A row's split is the ``with_inputs`` its ``dspy.Example`` states. Else it is
    ``input_fields``, the caller's split for rows that state none, such as plain dicts.
    Else the row is refused. The program is never read to decide which fields are
    inputs: DSPy runs ``program(**example.inputs())``, so the split is the user's to
    state, and a row may state one that differs from another's.

    The split is read through DSPy's public ``inputs()`` and ``labels()``, so a row
    carries exactly what DSPy would call the program with and score against.
    ``argument`` is False where the caller has no ``input_fields`` to offer, as for an
    authored optimize file, so the refusal does not suggest one.
    """
    import dspy

    split: list[dict[str, dict[str, Any]]] = []
    for index, row in enumerate(rows, start=1):
        if isinstance(row, dspy.Example):
            example = row
        elif isinstance(row, dict):
            example = dspy.Example(**row)
        else:
            raise TypeError(f"{name} row {index} is a {type(row).__name__}; a row is a dspy.Example or a dict")
        stated = _stated_inputs(example)
        if stated is not None and input_fields is not None:
            given = sorted(example.with_inputs(*input_fields).inputs().keys())
            if given != stated:
                raise ValueError(
                    f"input_fields={list(input_fields)!r} disagrees with {name} row {index}, whose "
                    f"with_inputs() states {stated!r}. State the split once: drop input_fields= "
                    "or the with_inputs() call."
                )
        elif stated is None:
            if input_fields is None:
                fields = ", ".join(f'"{key}"' for key in list(example.keys())[:1]) or '"question"'
                remedy = f"Mark them where you build the rows, as dspy.Example(...).with_inputs({fields})"
                if argument:
                    remedy += ", or pass input_fields=[...] for rows that are plain dicts"
                raise ValueError(f"{name} row {index} states no input fields. {remedy}.")
            example = example.with_inputs(*input_fields)
        split.append({"inputs": example.inputs().toDict(), "labels": example.labels().toDict()})
    return split


def _stated_inputs(example: Any) -> list[str] | None:
    """The input fields a row's ``with_inputs`` states, or None when it states none.

    DSPy's ``inputs()`` raises when ``with_inputs`` was never called, which is how its
    public API says a row carries no split.
    """
    try:
        return sorted(example.inputs().keys())
    except ValueError:
        return None


def lm_restore_preamble(declarations: dict[str, Any]) -> str:
    """The lines a packaged metric or proposer ends with to restore the run's LM declarations.

    The kernel reads a binding's protocol from these declarations, so a System One binding
    becomes a System One client.
    """
    return f"from cmpnd.lm_configuration import restore as _restore_lms\n_restore_lms({declarations!r})\n"


def _build_optimization_bundle(
    trainset: list[dict[str, dict[str, Any]]],
    valset: list[dict[str, dict[str, Any]]],
    metric: Callable[..., Any],
    proposer: Callable[..., Any] | None = None,
    lm_capabilities: dict[str, Any] | None = None,
) -> bytes:
    """Build the optimization-bundle ZIP: ``trainset.ndjson`` +
    ``valset.ndjson`` (one split row per line, as `_split_rows` builds it) + ``metric.py`` (the
    metric's recovered source). A run that declared its own proposer function adds
    ``proposer.py`` and ``proposer.json``, which names its entrypoint. A run that declared
    a DSPy ``InstructionProposer`` adds its settings as ``instruction_proposer.json``. A
    run with neither runs ``InstructionProposer()``."""
    metric_source = packaging._generate_metric_source(metric)
    if metric_source is None:
        raise ValueError(
            f"could not recover source for metric {getattr(metric, '__name__', metric)!r}; "
            "the metric must be a module-level function (not a lambda or a C callable)."
        )
    settings = instruction_proposer_settings(proposer)
    proposer_source = None
    if proposer is not None and settings is None:
        proposer_source = packaging.generate_proposer_source(proposer)
        if proposer_source is None:
            raise ValueError(
                f"could not recover source for proposer {getattr(proposer, '__name__', proposer)!r}; "
                "the proposer must be a module-level function (not a lambda or a C callable) — it "
                "runs in a sandbox from its own source, so there is nothing else to send."
            )

    if lm_capabilities:
        preamble = lm_restore_preamble(lm_capabilities)
        metric_source += "\n" + preamble
        if proposer_source is not None:
            proposer_source += "\n" + preamble

    def _ndjson(rows: list[Any]) -> str:
        return "\n".join(json.dumps(r) for r in rows) + "\n"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("trainset.ndjson", _ndjson(trainset))
        zf.writestr("valset.ndjson", _ndjson(valset))
        zf.writestr("metric.py", metric_source)
        # Written only when there is one: the member is optional, and a run that names no
        # proposer takes the platform's — so an empty file would read as a proposer that
        # proposes nothing, which a worker refuses.
        if proposer_source is not None:
            zf.writestr("proposer.py", proposer_source)
            # The name the source's marker states, said where the optimizer can read it.
            zf.writestr(
                PROPOSER_ENTRYPOINT_MEMBER,
                json.dumps({"proposer_entrypoint": getattr(proposer, "__name__", "propose")}),
            )
        if settings is not None:
            zf.writestr(INSTRUCTION_PROPOSER_MEMBER, json.dumps(settings))
    return buf.getvalue()


def _deployed_program(
    deployment_id: str,
    cfg: configuration.Config,
    score: float | None = None,
    optimization_run_id: str | None = None,
) -> execution.DeployedProgram:
    """Build a result from that deployment's persisted metadata when available."""
    signature = _deployment_signature_response(cfg, deployment_id)
    return execution.DeployedProgram(
        deployment_id,
        endpoint=cfg.endpoint,
        score=score,
        deployment_signature=signature,
        optimization_run_id=optimization_run_id,
    )


def optimize_deployment(
    deployment_id: str,
    *,
    cfg: configuration.Config,
    optimizer: str,
    trainset: list[Any],
    valset: list[Any] | None = None,
    metric: Callable[..., Any],
    input_fields: list[str] | None = None,
    proposer: Callable[..., Any] | None = None,
    config: dict[str, Any] | None = None,
    reflection_lm: str | Any | None = None,
    lms: dict[str, Any] | None = None,
    credential: credentials.Provider | None = None,
    max_metric_calls: int | None = None,
    auto: str | None = None,
    max_proposals: int | None = None,
    may_author_code: bool | None = None,
    seed: int = 0,
    poll_interval: float = 3.0,
    timeout: float = 600.0,
    labels: object = None,
) -> execution.DeployedProgram:
    """Optimize a deployment on ``cfg``'s account, and return the best deployment.

    ``cmpnd.Client.optimize_deployment`` calls this with its own config, and
    documents the arguments. The deployment already names its program and its
    model, so the run's ``default-lm`` comes from the deployment's signature.
    ``credential`` is the run's credential. ``input_fields`` splits the rows that state
    no split of their own (`_split_rows`).
    """
    # Every argument judged before anything is asked of the network, so a call that
    # cannot work says which argument is wrong rather than a failed run.
    check_optimizer(optimizer)
    run_labels = _run_labels(labels)
    credential_name = credentials.name_of(credential, "cmpnd.Client.optimize_deployment(provider=)")
    _check_metric_call(metric, optimizer=optimizer)
    if optimizer == "gepa" and valset is None:
        raise ValueError("gepa needs a valset")
    if optimizer != "gepa" and not trainset:
        raise ValueError(f"{optimizer} needs a non-empty trainset")
    if proposer is not None:
        _check_proposer(proposer, optimizer=optimizer)
    config = dict(config or {})
    _reflection_config(config, reflection_lm)
    _lms_config(config, lms)
    _search_settings(
        optimizer,
        config,
        has_proposer=proposer is not None,
        max_metric_calls=max_metric_calls,
        auto=auto,
        max_proposals=max_proposals,
        may_author_code=may_author_code,
        seed=seed,
    )
    train_rows = _split_rows(trainset, "trainset", input_fields)
    val_rows = _split_rows(valset or [], "valset", input_fields)

    program_id = deployment.declared_program_id(None, cfg)

    from . import lm_configuration

    bindings = {name: entry["model"] for name, entry in (config.get("lms") or {}).items()}
    bindings.update(lms or {})
    facts = _deployment_signature_facts(cfg, deployment_id)
    if facts is not None and facts.model:
        bindings["default-lm"] = facts.model
    declarations = lm_configuration.resolve(bindings)
    bundle = _build_optimization_bundle(train_rows, val_rows, metric, proposer, declarations)

    best_deployment_id, best_score, run_id = _run_optimization(
        cfg,
        bundle,
        deployment_id,
        optimizer=optimizer,
        program_id=program_id,
        credential_name=credential_name,
        config=config,
        may_author_code=may_author_code,
        seed=seed,
        poll_interval=poll_interval,
        timeout=timeout,
        labels=run_labels,
    )
    return _deployed_program(best_deployment_id, cfg, score=best_score, optimization_run_id=run_id)


def _run_labels(labels: object) -> dict[str, str | list[str]] | None:
    """An optimization run's labels as its request body carries them, or None to send none.

    The run's rollout, metric and reflection traces carry them. They are user labels,
    held to the rules ``cmpnd.Client.run_deployment`` holds a run's ``labels`` to, so a
    reserved key or a label past a cap raises ``ValueError`` before anything is sent.
    None stays None.
    """
    if labels is None:
        return None
    return trace_labels.to_wire(trace_labels.validate(labels, argument="labels"))


def _run_optimization(
    cfg: configuration.Config,
    bundle: bytes,
    deployment_id: str,
    *,
    optimizer: str,
    program_id: str | None = None,
    credential_name: str | None = None,
    config: dict[str, Any],
    may_author_code: bool | None,
    seed: int,
    poll_interval: float,
    timeout: float,
    labels: dict[str, str | list[str]] | None = None,
) -> tuple[str, float | None, str]:
    """Run one optimization of ``deployment_id``: initiate, upload, poll.

    One function for both front doors — the live-object API above and the authored file
    below — because what differs between them is what the bundle HOLDS, and nothing
    here reads it. Returns the run's result deployment, its best score and the run's id.
    A run that produced no result deployment returns ``deployment_id``.

    ``program_id`` names the program of the caller's own deployment,
    ``credential_name`` is the run's credential, and ``labels`` are the run's labels as
    :func:`_run_labels` returns them.
    """
    headers = {"X-API-Key": cfg.api_key, "Content-Type": "application/json"}
    run_config = dict(config)
    if optimizer == "gepa":
        run_config["seed"] = seed
    elif optimizer == "side_questions":
        run_config.setdefault("seed", seed)

    with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        initiated = _initiate_step(
            client,
            cfg.endpoints,
            headers,
            deployment_id,
            optimizer,
            run_config,
            may_author_code,
            program_id=program_id,
            credential_name=credential_name,
            labels=labels,
        )
        deployment.report_bindings(
            initiated, "optimize", named_credential=_names_a_credential(credential_name, run_config)
        )
        _upload_bundle(client, initiated, bundle, endpoints=cfg.endpoints, api_key=cfg.api_key)
        _report_accepted(initiated["optimization_id"])
        status = _poll_until_terminal(
            client,
            cfg.endpoints,
            headers,
            deployment_id,
            optimizer,
            initiated["optimization_id"],
            poll_interval,
            timeout,
        )

    return (
        status.get("result_deployment_id") or deployment_id,
        status.get("best_score"),
        initiated["optimization_id"],
    )


def _report_failed_calls(optimization_id: str, answer: dict[str, Any] | None) -> None:
    """Tell the caller which of the run's model calls a provider refused or failed.

    A program that catches a provider's error and goes on completes with nothing else to
    say why its scores are low, so the lines go to stderr whatever the run's status.
    """
    for line in provider_failures.failed_call_lines(answer):
        print(f"optimize: optimization {optimization_id}: {line}", file=sys.stderr)


def _report_accepted(optimization_id: str) -> None:
    """Tell the caller the run's id, and the command that watches it, once serve holds its bundle.

    The call blocks until the run settles, which can take an hour, so the id the caller
    needs to watch proposals arrive goes to stderr now rather than with the result.
    """
    print(
        f"optimize: optimization {optimization_id} accepted. Watch its proposals with "
        f"`cmpnd optimizations iterations {optimization_id} --full`.",
        file=sys.stderr,
    )


def list_candidates(run_id: str, *, cfg: configuration.Config) -> list[dict[str, Any]]:
    """The candidates of run ``run_id`` on ``cfg``'s account, with their instructions.

    Each is the route's row: ``candidate_id``, ``parent_candidate_id``, ``idx``,
    ``aggregate_score``, ``instructions`` and the search's own fields, in the order the
    search recorded them.
    """
    headers = {"X-API-Key": cfg.api_key}
    what = f"list the candidates of optimization {run_id}"
    with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        resp = _request(
            lambda: client.get(
                cfg.endpoints.url("GET", f"/api/v1/optimizations/{run_id}/candidates"),
                params={"include": "instructions"},
                headers=headers,
            ),
            what,
        )
    if not resp.is_success:
        raise OptimizeError.refused(what, resp)
    return list(resp.json().get("candidates") or [])


def deploy_candidate(run_id: str, candidate_id: str, *, cfg: configuration.Config) -> dict[str, Any]:
    """Create the version of run ``run_id``'s program that runs ``candidate_id``, and return serve's answer.

    The version runs the files of the deployment the run started from, with the
    candidate's instructions applied, so nothing is uploaded. The answer names the
    version (``deployment_id``), its ``status`` and ``program_id``, the run and candidate
    it runs, and ``created``, which is false when the candidate already had a version and
    nothing was created. No tag moves. The call is not re-sent when no answer came back,
    because a lost answer may hide a version the first request created.

    The platform answers only after it ingests the version's source, which can wait for
    a worker to load its kernel, so the call reads as long as a deployment's source
    upload does.
    """
    headers = {"X-API-Key": cfg.api_key}
    what = f"deploy candidate {candidate_id} of optimization {run_id}"
    timeout = httpx.Timeout(deployment._UPLOAD_TIMEOUT_SECONDS, connect=deployment._CONNECT_TIMEOUT_SECONDS)
    with _http.new_client(timeout=timeout) as client:
        resp = _request(
            lambda: client.post(
                cfg.endpoints.url("POST", f"/api/v1/optimizations/{run_id}/candidates/{candidate_id}/deploy"),
                headers=headers,
            ),
            what,
            retry_transport=False,
        )
    if not resp.is_success:
        raise OptimizeError.refused(what, resp)
    answer = _http._json_object(resp)
    if not answer.get("deployment_id"):
        raise OptimizeError(f"failed to {what}: the platform answered no deployment id")
    return answer


def start_continuation(
    run_id: str,
    *,
    cfg: configuration.Config,
    candidate: str | None = None,
    model: str | None = None,
    credential_name: str | None = None,
    reflection_model: str | None = None,
    reflection_credential_name: str | None = None,
    max_metric_calls: int | None = None,
    auto: str | None = None,
    max_proposals: int | None = None,
    labels: object = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
) -> dict[str, Any]:
    """Start a run from one candidate of the completed run ``run_id``, and return serve's answer.

    The answer names the new run (``optimization_id``), its deployment and optimizer, the
    run and ``ca_`` candidate it continues, the candidate's score and instructions, the
    ``model`` and ``credential_name`` the run spends, and its ``reflection_model`` and
    ``reflection_credential_name``. Serve deploys the candidate and reuses the parent's
    evaluation data and configuration, so the request carries only the candidate, the
    budget, an optional student model and credential, an optional reflection model and
    credential and the run's labels, and nothing is uploaded. Without ``labels`` the run
    carries the completed run's, and ``labels={}`` starts it with none. ``lm_overrides``
    sets the student's sampling parameters over the completed run's, and the answer
    echoes them. A continuation names its student model in ``model``, so overrides that
    set ``model`` raise ValueError.
    """
    if lm_overrides is not None and lm_overrides.model is not None:
        raise ValueError(
            f"lm_overrides sets model={lm_overrides.model!r}, and a continuation names its student model in "
            f"model=. Pass model={lm_overrides.model!r} instead"
        )
    overrides = lm_overrides.to_wire() if lm_overrides is not None else {}
    run_labels = _run_labels(labels)
    body: dict[str, Any] = {}
    _apply_budget(body, max_metric_calls=max_metric_calls, auto=auto, max_proposals=max_proposals, config_budgets=False)
    if candidate is not None:
        body["candidate_id"] = candidate
    if model is not None:
        body["model"] = model
    if credential_name is not None:
        body["credential_name"] = credential_name
    if reflection_model is not None:
        body["reflection_model"] = reflection_model
    if reflection_credential_name is not None:
        body["reflection_credential_name"] = reflection_credential_name
    if run_labels is not None:
        body["labels"] = run_labels
    if overrides:
        body["lm_overrides"] = overrides
    headers = {"X-API-Key": cfg.api_key, "Content-Type": "application/json"}
    what = f"continue optimization {run_id}"
    with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        # Like an initiate, this POST creates a run, so it is re-sent only when serve
        # says the first one did not land.
        resp = _request(
            lambda: client.post(
                cfg.endpoints.url("POST", f"/api/v1/optimizations/{run_id}/continue"), json=body, headers=headers
            ),
            what,
            retry_transport=False,
            retryable=retry.signalled_retryable,
        )
    if not resp.is_success:
        raise OptimizeError.refused(what, resp)
    answer = resp.json()
    if (reflection_model is not None or reflection_credential_name is not None) and "reflection_model" not in answer:
        _refuse_unreflected_continuation(answer)
    if overrides and "lm_overrides" not in answer:
        _refuse_unoverridden_continuation(answer)
    return answer


def _refuse_unoverridden_continuation(answer: dict[str, Any]) -> None:
    """Raise for a continuation an older platform started on its parent's student settings.

    Serve's answer echoes ``lm_overrides``. A platform that predates the field ignores it
    in the request, starts the run on the completed run's student settings, and its
    answer echoes none. The error names that run and how to stop it.
    """
    run = answer.get("optimization_id")
    run_id = run if isinstance(run, str) and run else None
    stop = f" Stop it with `cmpnd optimizations cancel {run_id}`." if run_id else ""
    raise OptimizeError(
        f"this platform predates setting a continuation's student LM settings, so it started {run_id or 'a run'} "
        f"with the completed run's settings.{stop} Continue without lm_overrides, or ask the platform's "
        "operator to upgrade.",
        error_code="lm_overrides_unsupported",
        optimization_id=run_id,
    )


def _refuse_unreflected_continuation(answer: dict[str, Any]) -> None:
    """Raise for a continuation an older platform started on its parent's reflection model.

    Serve's answer names ``reflection_model``. A platform that predates the field ignores
    it in the request, starts the run on the completed run's reflection model, and its
    answer names none. The error names that run and how to stop it.
    """
    run = answer.get("optimization_id")
    run_id = run if isinstance(run, str) and run else None
    stop = f" Stop it with `cmpnd optimizations cancel {run_id}`." if run_id else ""
    raise OptimizeError(
        f"this platform predates choosing a continuation's reflection model, so it started {run_id or 'a run'} "
        f"on the completed run's reflection model.{stop} Continue without reflection_model and "
        "reflection_provider, or ask the platform's operator to upgrade.",
        error_code="reflection_model_unsupported",
        optimization_id=run_id,
    )


def wait_for_continuation(
    started: dict[str, Any],
    *,
    cfg: configuration.Config,
    poll_interval: float = 3.0,
    timeout: float = 600.0,
) -> execution.DeployedProgram:
    """Wait for the run ``start_continuation`` answered ``started`` for, and return its best program."""
    headers = {"X-API-Key": cfg.api_key, "Content-Type": "application/json"}
    with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        status = _poll_until_terminal(
            client,
            cfg.endpoints,
            headers,
            started["deployment_id"],
            started["optimizer"],
            started["optimization_id"],
            poll_interval,
            timeout,
        )
    return _deployed_program(
        status.get("result_deployment_id") or started["deployment_id"],
        cfg,
        score=status.get("best_score"),
        optimization_run_id=started["optimization_id"],
    )


def _run_request(run_id: str, verb: str, path: str, *, cfg: configuration.Config) -> dict[str, Any]:
    """POST a user's request about run ``run_id`` to ``path`` and return serve's answer.

    ``verb`` names the request, ``pause``, ``resume`` or ``cancel``, and ``path`` spells its route whole.

    Each request is idempotent, as serve answers a repeated one the way it answered the
    first, so a transient answer is re-sent. A refusal raises OptimizeError with serve's
    code, such as ``not_dispatched``, ``not_paused`` or ``ended``, in ``error_code``.
    """
    headers = {"X-API-Key": cfg.api_key}
    what = f"{verb} optimization {run_id}"
    with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        resp = _request(
            lambda: client.post(cfg.endpoints.url("POST", path), headers=headers),
            what,
            optimization_id=run_id,
        )
    if resp.is_success:
        return resp.json()
    body = _http._json_object(resp)
    code = body.get("code")
    raise OptimizeError(
        f"failed to {what}: HTTP {resp.status_code}: {_error_detail(resp)}",
        status_code=resp.status_code,
        error_code=code if isinstance(code, str) else None,
        optimization_id=run_id,
        values=_http.refusal_values(body),
    )


def pause_optimization(run_id: str, *, cfg: configuration.Config) -> dict[str, Any]:
    """Ask serve to pause run ``run_id`` on ``cfg``'s account; ``cmpnd.Client.pause_optimization`` documents it."""
    return _run_request(run_id, "pause", f"/api/v1/optimizations/{run_id}/pause", cfg=cfg)


def cancel_optimization(run_id: str, *, cfg: configuration.Config) -> dict[str, Any]:
    """Stop run ``run_id`` on ``cfg``'s account; ``cmpnd.Client.cancel_optimization`` documents it."""
    return _run_request(run_id, "cancel", f"/api/v1/optimizations/{run_id}/cancel", cfg=cfg)


def delete_optimization(run_id: str, *, cfg: configuration.Config) -> None:
    """Delete run ``run_id`` on ``cfg``'s account; ``cmpnd.Client.delete_optimization`` documents it.

    The call is not re-sent when no answer came back, or when a gateway answered in
    serve's place, because either may hide a delete that landed, and a second delete of
    that run answers not found. Only serve's own `retryable` earns a re-send.
    """
    headers = {"X-API-Key": cfg.api_key}
    what = f"delete optimization {run_id}"
    with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        resp = _request(
            lambda: client.delete(cfg.endpoints.url("DELETE", f"/api/v1/optimizations/{run_id}"), headers=headers),
            what,
            retry_transport=False,
            retryable=retry.signalled_retryable,
            optimization_id=run_id,
        )
    if not resp.is_success:
        refused = OptimizeError.refused(what, resp)
        refused.optimization_id = run_id
        raise refused


def resume_optimization(
    run_id: str,
    *,
    cfg: configuration.Config,
    wait: bool = True,
    poll_interval: float = 3.0,
    timeout: float = 600.0,
) -> execution.DeployedProgram | dict[str, Any]:
    """Resume paused run ``run_id`` on ``cfg``'s account; ``cmpnd.Client.resume_optimization`` documents it."""
    answer = _run_request(run_id, "resume", f"/api/v1/optimizations/{run_id}/resume", cfg=cfg)
    if not wait:
        return answer
    return wait_for_continuation(
        {"optimization_id": run_id, "deployment_id": answer["deployment_id"], "optimizer": answer["optimizer"]},
        cfg=cfg,
        poll_interval=poll_interval,
        timeout=timeout,
    )


def continue_optimization(
    run_id: str,
    *,
    cfg: configuration.Config,
    candidate: str | None = None,
    model: str | None = None,
    credential_name: str | None = None,
    reflection_model: str | None = None,
    reflection_credential_name: str | None = None,
    max_metric_calls: int | None = None,
    auto: str | None = None,
    max_proposals: int | None = None,
    poll_interval: float = 3.0,
    timeout: float = 600.0,
    labels: object = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
) -> execution.DeployedProgram:
    """Run a continuation of ``run_id`` to the end, on ``cfg``'s account.

    ``cmpnd.Client.continue_optimization`` calls this and documents the arguments.
    """
    started = start_continuation(
        run_id,
        cfg=cfg,
        candidate=candidate,
        model=model,
        credential_name=credential_name,
        reflection_model=reflection_model,
        reflection_credential_name=reflection_credential_name,
        max_metric_calls=max_metric_calls,
        auto=auto,
        max_proposals=max_proposals,
        labels=labels,
        lm_overrides=lm_overrides,
    )
    return wait_for_continuation(started, cfg=cfg, poll_interval=poll_interval, timeout=timeout)


def optimize_authored(
    prepared: authored.PreparedOptimize,
    *,
    cfg: configuration.Config,
    optimizer: str,
    deployment_id: str | None = None,
    program_name: str | None = None,
    config: dict[str, Any] | None = None,
    reflection_lm: str | Any | None = None,
    lms: dict[str, Any] | None = None,
    lm_credentials: dict[str, credentials.Provider] | None = None,
    credential: credentials.Provider | None = None,
    provider: credentials.Provider | None = None,
    max_metric_calls: int | None = None,
    auto: str | None = None,
    max_proposals: int | None = None,
    may_author_code: bool | None = None,
    seed: int = 0,
    poll_interval: float = 3.0,
    timeout: float = 600.0,
    metadata: Any = None,
    labels: object = None,
) -> execution.DeployedProgram:
    """Optimize from an authored file's staged bundle on ``cfg``'s account, rather than from live objects.

    The CLI and the shell call this with their own key and endpoint.

    The metric and the proposer are the author's own bytes all the way to the kernel
    that calls them, which is what makes a hosted score and a local score comparable:
    they are the same program. Everything else — the budget, the reflection model, the
    named LMs, the run — is :func:`optimize_deployment`'s, and the checks a live-object call makes
    on its metric and proposer were already made by the import that staged this bundle.

    The program is deployed from the same bundle when the file binds one. When it does
    not, ``deployment_id`` names the program, and the metric's members are checked
    against that deployment's own before anything is uploaded: the two bundles mount as
    one directory on the executor, so a path they disagree about is refused, and it is
    worth refusing here where both files are in reach.

    ``program_name`` names the program, and resolves to its program id once for the
    deploy and the run. The platform refuses a deploy without one, except a server
    without program names, such as self-host release 2026-001, which accepts it. A name
    with ``deployment_id``, for a file that binds no program, is refused before it
    resolves, because that deployment already has its program.

    ``provider`` pays for the student's model as well as reflection unless a binding
    names its own provider. ``credential`` is its deprecated spelling.
    ``lm_credentials`` maps a binding the file's ``lms`` declares to the credential it
    spends instead, which the file itself cannot name. A ``cmpnd.HostedLM`` or
    ``cmpnd.SystemOne`` names one in a live-object call.

    ``labels`` are the run's labels, which its rollout, metric and reflection traces
    carry, as on :func:`optimize_deployment`. ``metadata`` is something else: the
    JSON object stored with the deployment record when the file binds a program, as
    ``cmpnd.Client.deploy_program`` stores it. No trace carries it.
    """
    check_optimizer(optimizer)
    run_labels = _run_labels(labels)
    credential_name = credentials.name_of(
        credentials.chosen(provider, credential, "optimize_authored"), "optimize_authored(provider=)"
    )
    config = dict(config or {})
    if prepared.facts.lms is not None:
        if lms is not None:
            raise ValueError("lms are bound by the authored file and were also given as an argument")
        if "lms" in config:
            raise ValueError("lms are bound by the authored file and were also given in config")
        if prepared.facts.lms:
            config["lms"] = prepared.facts.lms
    _reflection_config(config, reflection_lm)
    _lms_config(config, lms)
    _lm_credentials_config(config, lm_credentials)
    _search_settings(
        optimizer,
        config,
        has_proposer=prepared.facts.proposer_entrypoint is not None,
        max_metric_calls=max_metric_calls,
        auto=auto,
        max_proposals=max_proposals,
        may_author_code=may_author_code,
        seed=seed,
    )

    if prepared.program_bundle is None and deployment_id is not None and program_name is not None:
        raise ValueError(
            f"program name {program_name!r} cannot be given with a deployment id: the deployment already "
            "has its program, and the optimization runs under it"
        )
    program_id = deployment.program_for(None, program_name, cfg)

    facts = prepared.facts.program
    if prepared.program_bundle is not None:
        program_facts = prepared.facts.program or authored.ProgramFacts.minimal()
        deployment_id = str(
            deployment.deploy_bundle_under(
                prepared.program_bundle,
                program_facts,
                program_id,
                config=cfg,
                metadata=metadata,
                credential_name=credential_name,
                dependency_versions=prepared.dependency_versions,
                starts_run=True,
            )
        )
    elif deployment_id is None:
        raise ValueError(
            "this optimization has no program: the authored file binds none and no deployment id names one"
        )
    else:
        _refuse_conflicting_members(cfg, deployment_id, prepared.members)
        facts = _deployment_signature_facts(cfg, deployment_id)

    from . import lm_configuration

    bindings = {name: entry["model"] for name, entry in (config.get("lms") or {}).items()}
    bindings.update(lms or {})
    if facts is not None and facts.model:
        bindings["default-lm"] = facts.model
    declarations = lm_configuration.resolve(bindings)
    bundle = _authored_capabilities_bundle(prepared.optimization_bundle, declarations)

    best_deployment_id, best_score, run_id = _run_optimization(
        cfg,
        bundle,
        deployment_id,
        optimizer=optimizer,
        program_id=program_id,
        credential_name=credential_name,
        config=config,
        may_author_code=may_author_code,
        seed=seed,
        poll_interval=poll_interval,
        timeout=timeout,
        labels=run_labels,
    )
    return _deployed_program(best_deployment_id, cfg, score=best_score, optimization_run_id=run_id)


def _authored_capabilities_bundle(bundle: bytes, declarations: dict[str, Any]) -> bytes:
    """Add caller-resolved bindings without changing any authored source bytes."""
    if not declarations:
        return bundle
    from .lm_configuration import LMConfigurationError

    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        merged = dict(manifest.get("lm_capabilities") or {})
        for name, declaration in declarations.items():
            if name in merged and merged[name] != declaration:
                raise LMConfigurationError(f"conflicting LM capability declarations for binding {name!r}")
            merged[name] = declaration
        manifest["lm_capabilities"] = merged
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as updated:
            for member in archive.infolist():
                body = json.dumps(manifest).encode() if member.filename == "manifest.json" else archive.read(member)
                updated.writestr(member, body)
    return output.getvalue()


def _deployment_signature_facts(cfg: configuration.Config, deployment_id: str) -> authored.ProgramFacts | None:
    """Read an existing deployment's signature without making metadata a run prerequisite."""
    response = _deployment_signature_response(cfg, deployment_id)
    if response is None:
        return None
    metadata = response.metadata
    interface = metadata.interface if metadata is not None else None
    if interface is not None and interface.status == "known":
        inputs = interface.inputs or ()
        outputs = interface.outputs or ()
        signature_name = interface.signature_name
    else:
        inputs = ()
        outputs = ()
        signature_name = None
    return authored.ProgramFacts(
        # The signature read states the model and not its protocol, and only the model
        # resolves the program's capability declaration.
        lm={"model": response.litellm_model} if response.litellm_model else None,
        module_class=metadata.module.class_name if metadata is not None and metadata.module is not None else None,
        signature_name=signature_name,
        input_fields=[field.name for field in inputs],
        output_fields=[field.name for field in outputs],
        input_field_types=[field.annotation for field in inputs],
        output_field_types=[field.annotation for field in outputs],
    )


def _deployment_signature_response(
    cfg: configuration.Config,
    deployment_id: str,
) -> DeploymentSignatureResponse | None:
    """Read optional deployment metadata without turning enrichment into failure."""
    try:
        return _deployments.get_signature(
            deployment_id,
            api_key=cfg.api_key,
            endpoint=cfg.endpoints,
            timeout=_HTTP_TIMEOUT_SECONDS,
        )
    except (HTTPError, _http.ApiError, DeploymentMetadataError, TypeError, ValueError) as exc:
        logger.warning("optimize: could not read persisted metadata for %s: %s", deployment_id, exc)
        return None


def _refuse_conflicting_members(
    cfg: configuration.Config,
    deployment_id: str,
    members: dict[str, bytes],
) -> None:
    """Name a path the metric and the deployed program disagree about, before uploading.

    The executor mounts both bundles as ONE directory, because a metric and a program
    that import the same sibling are the common case and Python holds one module per
    name. So a path both hold with the same bytes is one file and a path they hold with
    different bytes has no answer — and the executor refuses it. Here, where both files
    are readable, the refusal can name what differs instead of what collided.

    A deployment whose source cannot be read is not a refusal: the executor applies the
    same rule with both bundles in hand, so the check is an earlier, better-worded copy
    of a verdict that stands either way.
    """
    headers = {"X-API-Key": cfg.api_key}
    conflicting: list[str] = []
    try:
        with _http.new_client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
            listing = client.get(
                cfg.endpoints.url("GET", f"/api/v1/deployments/{deployment_id}/source"), headers=headers
            )
            if not listing.is_success:
                return
            shared = sorted(set(listing.json().get("members") or []) & set(members))
            for name in shared:
                if name == "manifest.json":
                    # Every bundle has one and no two are alike: the deployment's names
                    # its program, this one names its metric. Neither is imported, and
                    # the executor reads each from its own bundle.
                    continue
                deployed = client.get(
                    cfg.endpoints.url("GET", f"/api/v1/deployments/{deployment_id}/source"),
                    params={"path": name},
                    headers=headers,
                )
                if deployed.is_success and deployed.content != members[name]:
                    conflicting.append(name)
    except httpx.HTTPError:
        return
    if conflicting:
        raise ValueError(
            f"deployment {deployment_id} already carries {', '.join(conflicting)} with different bytes. "
            "The metric and the program are imported from one directory, so one path cannot be two files: "
            "include the deployment's own copy, or rename the file the metric brings."
        )


def _error_detail(resp: httpx.Response) -> str:
    """The server's message as text, from a flat or a nested ``error``, or the
    body when it sent none, followed by a server fault's request id."""
    detail = _http.server_detail(resp) or "no error body"
    if quote := _http.request_id_sentence(resp):
        detail += f" {quote}"
    return detail


def _request(
    send: Callable[[], httpx.Response],
    what: str,
    *,
    deadline: float | None = None,
    retry_transport: bool = True,
    retryable: Callable[[httpx.Response], bool] | None = None,
    wait_out_transients: Callable[[], OptimizeError] | None = None,
    optimization_id: str | None = None,
) -> httpx.Response:
    """Run an httpx call, riding through transient failures, and convert a
    network-level failure into OptimizeError.

    Returns the first answer that is *not* transient — successful or not, so the
    caller reads the status itself. ``what`` is the verb phrase both the error
    ("failed to {what}") and the tolerance log are built from.

    ``httpx.RequestError`` (timeouts, connection errors, etc.) is raised *before*
    any HTTP response exists — distinct from a non-2xx status. Wrapping it keeps
    optimize_deployment()'s documented contract intact (ValueError / OptimizeError /
    OptimizeFailed) so a flaky connection or a cold start that exceeds the
    per-request timeout surfaces as an actionable OptimizeError, not a raw httpx
    exception the caller never agreed to handle. ``retry_transport=False`` is for
    a call whose re-send would be unsafe when no answer came back at all.

    Riding through is never silent: a survived blip warns, and an exhausted
    budget names the count and the window in the error's own sentence.

    ``wait_out_transients`` is for a call that waits on something long-lived, such as a
    run's status poll. Transient answers are then ridden through until
    ``deadline`` rather than for the bounded budget, because serve answers 502, 503 or
    504 through a release and its run keeps going meanwhile. The start of each stretch
    is logged, and the deadline raises the error it returns. A network error keeps the
    bounded budget. ``optimization_id`` names the run on every error this raises.
    """
    is_transient = retryable if retryable is not None else retry.is_retryable
    tally = retry.TransientTally()
    while True:
        try:
            resp = send()
        except httpx.RequestError as exc:
            if not retry_transport:
                raise OptimizeError(f"failed to {what}: network error: {exc}", optimization_id=optimization_id) from exc
            tally.record(type(exc).__name__, at=time.monotonic(), sample=str(exc))
            if not _wait_before_retry(tally, None, deadline):
                raise OptimizeError(
                    f"failed to {what}: gave up after {tally.describe(time.monotonic())}: network error: {exc}",
                    optimization_id=optimization_id,
                ) from exc
            continue

        if resp.is_success or not is_transient(resp):
            if tally.count:
                logger.warning("cmpnd: rode through %s to %s", tally.describe(time.monotonic()), what)
            return resp

        tally.record(str(resp.status_code), at=time.monotonic(), sample=resp.text)
        if wait_out_transients is not None:
            if tally.count == 1:
                logger.warning(
                    "cmpnd: serve answered HTTP %s to %s; the run goes on meanwhile, so this call waits "
                    "until serve answers again or its timeout",
                    resp.status_code,
                    what,
                )
            if not _wait_before_retry(tally, resp, deadline, bounded=False):
                raise wait_out_transients()
            continue
        if not _wait_before_retry(tally, resp, deadline):
            raise OptimizeError(
                f"failed to {what}: gave up after {tally.describe(time.monotonic())}: "
                f"HTTP {resp.status_code}: {_error_detail(resp)}",
                status_code=resp.status_code,
                optimization_id=optimization_id,
                values=_http.refusal_values(_http._json_object(resp)),
            )


def _wait_before_retry(
    tally: retry.TransientTally, resp: httpx.Response | None, deadline: float | None, *, bounded: bool = True
) -> bool:
    """Wait out the backoff, or report that there is no next attempt.

    False when the budget is spent, or when the caller's own deadline leaves no
    room: that deadline is the outer bound of the whole call, so a backoff wait
    is clipped by it rather than overshooting it.

    **Clipping the wait is not on its own enough**, which is why the deadline is
    re-read after sleeping rather than only before. A wait clipped to land
    exactly on the deadline would otherwise authorize one more attempt, and that
    attempt carries its own HTTP timeout — so the call would return well past
    the bound it documents, by a margin the deadline never sees. Waking with no
    time left is the same answer as never having had any.
    """
    now = time.monotonic()
    if bounded and tally.exhausted(now):
        return False
    delay = retry.delay_for(tally.count - 1, resp)
    if deadline is not None:
        remaining = deadline - now
        if remaining <= 0:
            return False
        delay = min(delay, remaining)
    time.sleep(delay)
    return deadline is None or time.monotonic() < deadline


def _names_a_credential(credential_name: str | None, config: dict[str, Any]) -> bool:
    """Whether an optimize call names a credential: the run's, the reflection's, or a binding's."""
    if credential_name is not None or config.get("reflection_credential") is not None:
        return True
    declared = config.get("lms")
    return isinstance(declared, dict) and any(
        isinstance(entry, dict) and entry.get("credential") is not None for entry in declared.values()
    )


def _initiate_step(
    client: httpx.Client,
    endpoints: Endpoints,
    headers: dict[str, str],
    deployment_id: str,
    optimizer: str,
    config: dict[str, Any],
    may_author_code: bool | None = None,
    *,
    program_id: str | None = None,
    credential_name: str | None = None,
    labels: dict[str, str | list[str]] | None = None,
) -> dict[str, Any]:
    """POST one optimize run to serve with ``data:"upload"``; return the 201 body. Raises
    OptimizeError carrying the server's error on any non-2xx (e.g. 409/422).

    ``may_author_code`` and ``program_id`` are left out of the body when None, so
    the platform applies its own default and the deployment's program. ``labels``,
    the run's labels, are left out when there are none.

    This POST mints a step, so it is re-sent only when the first one is known
    not to have landed — which is exactly what the server signalling
    ``retryable`` says, and only that. A 502/504 is *not* enough: it comes from
    a hop between us and the server, which cannot know whether the server
    processed the request, and re-sending on that guess is how a caller ends up
    with two optimizations for one step. A network error is not re-sent for the
    same reason, one step further out: with no answer at all it is unknowable
    whether the step was created, and a duplicate is a worse outcome than one
    loud failure.
    """
    what = f"initiate {optimizer} step"
    body: dict[str, Any] = {"data": "upload", "config": config}
    if may_author_code is not None:
        body["may_author_code"] = may_author_code
    if program_id is not None:
        body["program_id"] = program_id
    if credential_name is not None:
        body["credential"] = credential_name
    if labels:
        body["labels"] = labels
    resp = _request(
        lambda: client.post(
            endpoints.url("POST", f"/api/v1/deployments/{deployment_id}/optimize/{optimizer}"),
            json=body,
            headers=headers,
        ),
        what,
        retry_transport=False,
        retryable=retry.signalled_retryable,
    )
    if resp.is_success:
        return resp.json()
    raise OptimizeError.refused(what, resp)


def _upload_bundle(
    client: httpx.Client, initiated: dict[str, Any], bundle: bytes, *, endpoints: Endpoints, api_key: str
) -> None:
    """PUT the optimization bundle, raw, to the slot the initiate step returned.

    Serve answers an ``awaiting_data`` initiate with an ``upload_url`` on its own
    bundle route, and authenticates that route with the API key. The key rides
    the PUT only when ``upload_url`` is on the API address's origin
    (``_http.upload_auth_headers``).

    The slot pins its destination, so re-sending the same bytes writes the same
    object. That makes this call idempotent, so it rides through a transient answer
    and a transport blip alike.

    Serve accepted the run before this call, so every error names its
    ``optimization_id``.
    """
    run_id = initiated.get("optimization_id")
    upload_url = initiated.get("upload_url")
    if not upload_url:
        raise OptimizeError("upload step did not return an upload_url", optimization_id=run_id)
    what = "upload optimization bundle"
    headers = {"Content-Type": "application/zip", **_http.upload_auth_headers(upload_url, endpoints, api_key)}
    resp = _request(lambda: client.put(upload_url, content=bundle, headers=headers), what, optimization_id=run_id)
    if not resp.is_success:
        body = (resp.text or "").strip()[:400]
        raise OptimizeError(
            f"failed to {what}: HTTP {resp.status_code}: {body}", status_code=resp.status_code, optimization_id=run_id
        )


# The `queued_reason` serve gives a run it holds because the run's org already runs as
# many hosted optimizations as its plan allows.
_QUEUED_FOR_ORG_LIMIT = "org_concurrency_limit"


def _poll_until_terminal(
    client: httpx.Client,
    endpoints: Endpoints,
    headers: dict[str, str],
    deployment_id: str,
    optimizer: str,
    optimization_id: str,
    poll_interval: float,
    timeout: float,
) -> dict[str, Any]:
    """Poll the optimization status until ``completed`` or ``failed``. Returns
    the completed status dict (incl. ``result_deployment_id``/``best_score``);
    raises OptimizeFailed on ``failed``, OptimizationPaused on ``paused``, and
    OptimizeError on a 4xx or the timeout. Every error names the run.

    This is the call a caller blocks on for the length of a run, so a transient
    answer must not destroy it: serve answers 502, 503 or 504 through a release
    while the run keeps going, so the poll waits those out until the run settles
    or ``timeout``, and says it is waiting. A reset connection is
    ridden through on the bounded budget, and a 404 gets the short grace
    explained at ``_MISSING_GRACE_SECONDS``. ``timeout`` stays the outer bound —
    no retry extends the poll past it.
    """
    url = endpoints.url("GET", f"/api/v1/deployments/{deployment_id}/optimize/{optimizer}/{optimization_id}")
    what = f"poll {optimizer} status"
    start = time.monotonic()
    deadline = start + timeout
    first_missing: float | None = None
    # The last status the worker reported, so a timeout discovered at the wire can
    # say what the run was doing when the clock ran out.
    last_status: object = None
    # Whether the caller has been told the run waits on its org's cap. Once is enough,
    # because the poll repeats the same answer until a place frees.
    warned_org_limit = False

    def _tolerate(resp: httpx.Response) -> bool:
        nonlocal first_missing
        if resp.status_code == 404:
            now = time.monotonic()
            if first_missing is None:
                first_missing = now
            return now - first_missing < _MISSING_GRACE_SECONDS
        return retry.is_retryable(resp)

    def _ran_out_of_time(status: object) -> OptimizeError:
        # One sentence for "the step ran out of time", raised from both places
        # that can discover it, so the caller cannot get two different accounts
        # of the same ending.
        return OptimizeError(
            f"optimization {optimization_id} did not finish within {timeout}s (last status: {status!r}). "
            f"It goes on without this call: `cmpnd optimizations show {optimization_id}` reports it.",
            optimization_id=optimization_id,
        )

    def _send() -> httpx.Response:
        # **The one place the deadline is enforced**, because it is the only one
        # that cannot be raced: every other check answers "is there time left?"
        # some instant before the request is actually made, and the clock can
        # cross the deadline in between. Asking here, immediately before going to
        # the wire, is what makes "no request outlives the deadline" true rather
        # than merely likely.
        #
        # The bound matters as much as the refusal: a poll begun just before the
        # deadline with a full HTTP timeout would overrun it by the width of one
        # request, so what is left of the deadline is the request's own timeout.
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise _ran_out_of_time(last_status)
        budget = min(_HTTP_TIMEOUT_SECONDS, remaining)
        return client.get(
            url,
            headers={"X-API-Key": headers["X-API-Key"]},
            # Spelled per-phase because that is what httpx enforces; see
            # _CONNECT_TIMEOUT_SECONDS for why connect gets a shorter cap.
            timeout=httpx.Timeout(budget, connect=min(_CONNECT_TIMEOUT_SECONDS, budget)),
        )

    while True:
        resp = _request(
            _send,
            what,
            deadline=deadline,
            retryable=_tolerate,
            wait_out_transients=lambda: _ran_out_of_time(last_status),
            optimization_id=optimization_id,
        )
        if not resp.is_success:
            raise OptimizeError(
                f"failed to {what}: HTTP {resp.status_code}: {_error_detail(resp)}",
                status_code=resp.status_code,
                optimization_id=optimization_id,
                values=_http.refusal_values(_http._json_object(resp)),
            )
        first_missing = None
        status_data = resp.json()
        status = status_data.get("status")
        last_status = status
        if status == "completed":
            _report_failed_calls(optimization_id, status_data)
            return status_data
        if status == "failed":
            _report_failed_calls(optimization_id, status_data)
            raise OptimizeFailed(
                status_data.get("error"),
                optimization_id=optimization_id,
                cause=provider_failures.cause_message(status_data),
            )
        if status == "paused":
            # A paused run waits for its user, so polling it until the timeout would only
            # hide what the user has to do.
            detail = status_data.get("pause_detail")
            _report_failed_calls(optimization_id, detail if isinstance(detail, dict) else None)
            raise OptimizationPaused(
                optimization_id, status_data.get("pause_reason"), detail if isinstance(detail, dict) else None
            )
        if status == "queued" and status_data.get("queued_reason") == _QUEUED_FOR_ORG_LIMIT and not warned_org_limit:
            warned_org_limit = True
            logger.warning(
                "optimization %s is waiting: your org's plan allows %s hosted optimization(s) at once "
                "and %s are running. It starts when one finishes. To free a place now, run "
                "`cmpnd optimizations list --status running` and `cmpnd optimizations cancel <id>`.",
                optimization_id,
                status_data.get("concurrency_limit"),
                status_data.get("running_optimizations"),
            )
        if time.monotonic() - start > timeout:
            raise _ran_out_of_time(status)
        # Clipped like a backoff, for the same reason: this wait is inside the
        # caller's budget, not on top of it. Waking with nothing left needs no
        # check of its own — `_send` refuses at the wire, which is the only place
        # the answer cannot go stale between asking and acting on it.
        time.sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))
