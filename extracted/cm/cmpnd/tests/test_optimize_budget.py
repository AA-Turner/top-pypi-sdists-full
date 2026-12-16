"""`cmpnd.Client.optimize_deployment()` refuses a run with no budget, before any network call.

A budget is mandatory: the optimizer
(``optimizer/gepa/config.go``'s ``Config.Budget``)
refuses a request naming none rather than picking a number, so that a run's spend
is always something the caller asked for. That refusal is correct and badly
placed — it surfaces four hops away as a failed run rather than as a rejected
argument — so the same answer is given at the call, alongside the metric-arity and
``reflection_lm`` refusals that already work this way.

These tests never reach the network: the budget check runs before the
deployment's signature is read.
"""

from __future__ import annotations

import httpx
import pytest

import cmpnd
from cmpnd import optimization
from cmpnd_ingest.endpoints import Endpoints


def _sdk() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")


def _feedback_metric(gold, pred, trace, pred_name, pred_trace):
    return None


def test_optimize_refuses_a_run_with_no_budget():
    with pytest.raises(ValueError, match=r'a budget is required.*, or config=\{"max_full_evals": N\}\. '):
        _sdk().optimize_deployment(
            "d_0123456789ab",
            optimizer="gepa",
            trainset=[],
            valset=[],
            metric=_feedback_metric,
            reflection_lm="openai/gpt-4o",
        )


def test_optimize_refuses_two_budgets():
    """Refused rather than ranked. GEPA's precedence would silently drop one, and a
    caller who set both disagreed with themselves about how much to spend."""
    with pytest.raises(
        ValueError, match=r"more than one budget.*\['auto', 'max_full_evals', 'max_metric_calls', 'max_proposals'\]"
    ):
        _sdk().optimize_deployment(
            "d_0123456789ab",
            optimizer="gepa",
            trainset=[],
            valset=[],
            metric=_feedback_metric,
            reflection_lm="openai/gpt-4o",
            max_metric_calls=60,
            auto="light",
        )


def test_optimize_refuses_a_budget_given_twice():
    """The budget was reachable through ``config`` before it had parameters of its
    own, and still is — but saying it in both places is the same disagreement."""
    with pytest.raises(ValueError, match="both as an argument and in config"):
        _sdk().optimize_deployment(
            "d_0123456789ab",
            optimizer="gepa",
            trainset=[],
            valset=[],
            metric=_feedback_metric,
            reflection_lm="openai/gpt-4o",
            max_metric_calls=60,
            config={"max_metric_calls": 60},
        )


def test_optimize_refuses_an_unknown_auto_size():
    with pytest.raises(ValueError, match="unknown auto budget"):
        _sdk().optimize_deployment(
            "d_0123456789ab",
            optimizer="gepa",
            trainset=[],
            valset=[],
            metric=_feedback_metric,
            reflection_lm="openai/gpt-4o",
            auto="enormous",
        )


@pytest.mark.parametrize(
    "budget",
    [
        {"max_metric_calls": 60},
        {"auto": "light"},
        {"config": {"max_full_evals": 2}},
    ],
)
def test_a_budget_passes_the_check_and_the_run_proceeds(budget, monkeypatch):
    """Each accepted form gets past the budget check. Proven by the NEXT step: the
    call reaches the step loop, which is downstream of the budget."""
    monkeypatch.setattr(optimization, "_deployment_signature_facts", lambda *args: None)

    def reached(*args, **kwargs):
        raise RuntimeError("reached the step loop")

    monkeypatch.setattr(optimization, "_run_optimization", reached)
    with pytest.raises(RuntimeError, match="reached the step loop"):
        _sdk().optimize_deployment(
            "d_0123456789ab",
            optimizer="gepa",
            trainset=[],
            valset=[],
            metric=_feedback_metric,
            reflection_lm="openai/gpt-4o",
            **budget,
        )


def test_the_declaration_about_code_travels_only_when_it_is_made():
    """`may_author_code` reaches serve as the caller's word, or not at all.

    Omitted when unset, because the DEFAULT is the platform's — writing a `dspy.Flex` is
    already the declaration — and an SDK that stamped `true` would put a second copy of
    that default in the place hardest to change, since every released SDK keeps sending
    whatever it was built with.
    """
    sent: list[dict] = []

    class Recorder:
        def post(self, url, json, headers):  # noqa: A002 — httpx's own parameter name
            sent.append(json)
            return httpx.Response(201, json={"optimization_id": "op_1", "status": "awaiting_data"})

    for declared, want in ((None, None), (False, False), (True, True)):
        sent.clear()
        optimization._initiate_step(
            Recorder(),  # pyright: ignore[reportArgumentType] — only `.post` is reached
            Endpoints("https://serve.test"),
            {},
            "d_1",
            "gepa",
            {"max_metric_calls": 10},
            declared,
        )
        assert len(sent) == 1
        if want is None:
            assert "may_author_code" not in sent[0], "an unset declaration must not be sent"
        else:
            assert sent[0]["may_author_code"] is want


# Every combination of the budget terms, and whether a run states a budget with it: one
# term, or max_proposals with max_metric_calls, which stops at whichever the run reaches
# first. The optimizer's Config.validate and serve's checkGEPABudget hold the same rule.
_BUDGET_COMBINATIONS = [
    ({"max_proposals": 10}, True),
    ({"max_metric_calls": 400}, True),
    ({"auto": "light"}, True),
    ({"config": {"max_full_evals": 2}}, True),
    ({"max_proposals": 10, "max_metric_calls": 400}, True),
    ({"max_proposals": 10, "config": {"max_metric_calls": 400}}, True),
    ({}, False),
    ({"max_proposals": 0}, False),
    ({"max_proposals": -2}, False),
    ({"max_proposals": True}, False),
    ({"max_proposals": 2.5}, False),
    ({"max_proposals": 10, "auto": "light"}, False),
    ({"max_proposals": 10, "config": {"max_full_evals": 2}}, False),
    ({"max_metric_calls": 400, "auto": "light"}, False),
    ({"max_proposals": 10, "max_metric_calls": 400, "auto": "light"}, False),
    ({"auto": "light", "config": {"max_full_evals": 2}}, False),
]


@pytest.mark.parametrize(("budget", "accepted"), _BUDGET_COMBINATIONS)
def test_apply_budget_holds_every_combination_to_the_rule(budget, accepted):
    config = dict(budget.get("config", {}))
    arguments = {
        "max_metric_calls": budget.get("max_metric_calls"),
        "auto": budget.get("auto"),
        "max_proposals": budget.get("max_proposals"),
    }
    if accepted:
        optimization._apply_budget(config, **arguments)
        for key in ("max_metric_calls", "auto", "max_proposals"):
            if budget.get(key) is not None:
                assert config[key] == budget[key]
    else:
        with pytest.raises(ValueError, match="budget"):
            optimization._apply_budget(config, **arguments)


def test_a_refusal_names_the_proposal_budget_and_the_pair():
    with pytest.raises(ValueError) as refused:
        optimization._apply_budget({}, max_metric_calls=None, auto=None, max_proposals=None)
    message = str(refused.value)
    assert "max_proposals=N" in message and "max_metric_calls" in message and "both" in message


def test_a_proposal_budget_reaches_the_runs_config(monkeypatch):
    """`max_proposals` rides the run's config to serve, beside the reflection model."""
    monkeypatch.setattr(optimization, "_deployment_signature_facts", lambda *args: None)
    seen: list[dict] = []

    def reached(*args, **kwargs):
        seen.append(kwargs["config"])
        raise RuntimeError("reached the step loop")

    monkeypatch.setattr(optimization, "_run_optimization", reached)
    with pytest.raises(RuntimeError, match="reached the step loop"):
        _sdk().optimize_deployment(
            "d_0123456789ab",
            optimizer="gepa",
            trainset=[],
            valset=[],
            metric=_feedback_metric,
            reflection_lm="openai/gpt-4o",
            max_proposals=10,
        )
    assert seen and seen[0]["max_proposals"] == 10
