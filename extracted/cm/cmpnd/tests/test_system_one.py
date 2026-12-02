"""``cmpnd.SystemOne`` — a run's binding for a System One decision model.

A System One model (TypeSafe's Jev, or the same schema served by another gateway) is
not a chat model: a hosted judge built on ``dspy.experimental.TypeSafe`` asks it a set of
questions about a state. ``cmpnd.SystemOne(model)`` in ``lms`` is the one way a run says
a binding is one, and these tests hold the two things it writes: the binding serve
resolves a credential for and checks against ``system_one``, and the declaration the
kernel builds its client from.
"""

from __future__ import annotations

import pytest

import cmpnd
from cmpnd import credentials, optimization
from cmpnd import lm_configuration as lc


@pytest.fixture(autouse=True)
def reset():
    lc.reset()
    yield
    lc.reset()


def _config(lms):
    config: dict = {}
    optimization._lms_config(config, lms)
    return config


def test_a_system_one_binding_travels_as_its_model_and_its_protocol():
    """Serve checks the credential it resolves against the binding's protocol, so the wire
    entry says ``system_one``. It carries no sampling, because System One takes none, and
    no credential, so the binding spends the run's credential or the org default."""
    assert _config({"judge": cmpnd.SystemOne("lunaroute/djev")}) == {
        "lms": {"judge": {"model": "lunaroute/djev", "protocol": "system_one"}}
    }


def test_a_system_one_binding_names_its_own_credential():
    luna = credentials._mint("luna-exec", ("chat_completions", "system_one"), "https://gw.lunaroute.com")
    assert _config({"judge": cmpnd.SystemOne("lunaroute/djev", provider=luna)}) == {
        "lms": {"judge": {"model": "lunaroute/djev", "protocol": "system_one", "credential": "luna-exec"}}
    }


def test_a_system_one_credential_named_by_a_string_is_refused():
    with pytest.raises(TypeError, match=r"client\.get_provider\('luna-exec'\)"):
        cmpnd.SystemOne("lunaroute/djev", provider="luna-exec")  # pyright: ignore[reportArgumentType]


def test_its_declaration_says_system_one():
    judge = cmpnd.SystemOne("typesafe/jev-latest")
    assert lc.resolve({"judge": judge}) == {"judge": {"model": "typesafe/jev-latest", "protocol": "system_one"}}


def test_a_chat_declaration_carries_no_protocol():
    """Chat is what a declaration without the key already means."""
    lm = type("LM", (), {"model": "openai/gpt-4o"})()
    lc.configure_lm(lm, supported_params=["response_format"])
    assert "protocol" not in lc.resolve({"critic": lm})["critic"]


def test_a_restored_system_one_declaration_round_trips():
    declaration = {"model": "lunaroute/clef-flash", "protocol": "system_one"}
    lc.restore({"judge": declaration})
    assert lc.resolve({"judge": "lunaroute/clef-flash"}) == {"judge": declaration}


@pytest.mark.parametrize(
    "declaration, match",
    [
        ({"protocol": "embedding"}, "protocol"),
        ({"protocol": "typesafe"}, "protocol"),
        ({"protocol": "system_one", "supported_params": []}, "takes no"),
        ({"protocol": "system_one", "supported_params": ["temperature"]}, "takes no"),
        ({"protocol": "system_one", "supports_response_schema": False}, "takes no"),
        ({"protocol": "system_one", "supports_function_calling": True}, "takes no"),
        ({"protocol": "system_one", "supports_reasoning": True}, "takes no"),
    ],
)
def test_an_unusable_protocol_declaration_is_refused(declaration, match):
    with pytest.raises(lc.LMConfigurationError, match=match):
        lc.restore({"judge": {"model": "typesafe/jev-latest", **declaration}})


@pytest.mark.parametrize("model", ["", "  ", 42])
def test_a_system_one_model_must_name_a_model(model):
    with pytest.raises(ValueError, match="SystemOne"):
        cmpnd.SystemOne(model)


def test_a_system_one_model_needs_no_credential_prefix():
    """The credential comes from the call, so the model is only what the endpoint is asked
    for. The platform drops a first segment on the wire, as it does for every binding."""
    assert cmpnd.SystemOne("jev-latest").model == "jev-latest"


class TypeSafe:
    """Stands in for ``dspy.experimental.TypeSafe``, which DSPy releases before 3.4 lack.
    The refusal reads the decision-client flag, as DSPy's own ``Predict`` does."""

    supports_decision_requests = True

    def __init__(self, model):
        self.model = model


def test_a_decision_client_in_lms_points_at_system_one():
    """A ``TypeSafe`` carries a key and a URL, not a credential name, so it cannot be a
    hosted binding. The refusal says what to write instead."""
    with pytest.raises(ValueError, match=r"cmpnd\.SystemOne"):
        _config({"judge": TypeSafe("jev-latest")})
