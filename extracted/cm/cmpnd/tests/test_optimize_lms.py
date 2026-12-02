"""``optimize(lms=…)`` — the LMs a run declares under names of its own.

The gap this closes: a metric is user code, it reaches a model the same way a program's
predictors do, and a judge that wants a stronger model than the student had nowhere to
say so. It was served the student's answer, scored, and nothing recorded the
substitution — which reads as a search that converged on a bad candidate rather than as
a configuration mistake.

These tests never reach the network: ``_lms_config`` runs before
``configuration.require_config()``, which is the whole point of refusing here.
"""

from __future__ import annotations

import pathlib

import pytest
import yaml

from cmpnd import optimization

from .test_optimize_reflection_lm import _LM


def _config(lms, base=None):
    config: dict = dict(base or {})
    optimization._lms_config(config, lms)
    return config


def test_a_bare_model_name_is_a_binding_with_no_sampling():
    """The cheap path is as cheap here as it is for ``reflection_lm``: a name is an LM
    that asks its provider for nothing in particular."""
    assert _config({"critic": "openai/gpt-4o"}) == {
        "lms": {"critic": {"model": "openai/gpt-4o", "protocol": "chat_completions"}}
    }


def test_an_lm_travels_as_its_model_and_its_sampling():
    """The declaration shape the dispatch reads: the model it resolves a credential from,
    and what that name asks its provider for, nested rather than flattened beside it."""
    assert _config({"critic": _LM("openai/gpt-4o", max_tokens=4000, temperature=0.2)}) == {
        "lms": {
            "critic": {
                "model": "openai/gpt-4o",
                "protocol": "chat_completions",
                "sampling": {"max_tokens": 4000, "temperature": 0.2},
            }
        }
    }


def test_the_whole_shared_vocabulary_travels():
    """The same allow-list ``reflection_lm`` extracts through, applied independently —
    which is the property that makes "the object that crosses cannot hold a credential"
    structural rather than remembered. Narrowing tighter here is what silently deletes a
    caller's ``top_p``."""
    asked = {key: 1 for key in optimization.SAMPLING_KEYS}
    assert _config({"critic": _LM("openai/gpt-4o", **asked)})["lms"]["critic"]["sampling"] == asked


def test_several_bindings_each_carry_their_own():
    """Two names, two models, two sets of sampling. A binding is an authority of its own,
    so nothing about one is inferred from another — including two bindings that name the
    same model and are spent for different things, which the NAME is what tells apart."""
    config = _config(
        {
            "critic": _LM("openai/gpt-4o", max_tokens=4000),
            "summarizer": _LM("openai/gpt-4o", max_tokens=256),
        }
    )
    assert config["lms"] == {
        "critic": {"model": "openai/gpt-4o", "protocol": "chat_completions", "sampling": {"max_tokens": 4000}},
        "summarizer": {"model": "openai/gpt-4o", "protocol": "chat_completions", "sampling": {"max_tokens": 256}},
    }


def test_a_key_on_a_bound_lm_is_refused():
    """The same refusal ``reflection_lm`` makes, from the same function, for the same
    reason: a run spends only sealed credentials, so a key set here would be discarded."""
    with pytest.raises(ValueError, match="api_key"):
        _config({"critic": _LM("openai/gpt-4o", api_key="x")})


def test_an_address_on_a_bound_lm_passes_and_is_not_sent():
    """An ``api_base`` serves the laptop run. Hosted, the credential's address decides."""
    config = _config({"critic": _LM("openai/gpt-4o", api_base="https://gw.example.test/v1")})
    assert config["lms"]["critic"] == {"model": "openai/gpt-4o", "protocol": "chat_completions"}


def test_the_refusal_names_the_binding_the_caller_wrote():
    """``lms['critic']`` rather than ``lms``: a caller with three bindings should not have
    to bisect to find which one carries the key."""
    with pytest.raises(ValueError) as caught:
        _config({"other": "openai/gpt-4o", "critic": _LM("openai/gpt-4o", api_key="sk-mine")})
    message = str(caught.value)

    assert "lms['critic']" in message
    assert "provider keys your organization added" in message
    assert "cmpnd providers add NAME --type openai" in message


def test_a_credential_is_refused_even_though_dump_state_hides_it():
    """Reading the LIVE kwargs is what makes this check see anything: dspy's own
    ``dump_state`` documents itself as excluding API keys, so a check reading the state
    would pass every LM that actually holds one."""
    lm = _LM("openai/gpt-4o", api_key="sk-real")
    assert "api_key" not in lm.dump_state()
    with pytest.raises(ValueError, match="api_key"):
        _config({"critic": lm})


def test_the_reserved_name_is_refused_naming_it():
    """One namespace and one loud collision, rather than a precedence rule nobody would
    remember at the moment it mattered. ``default-lm`` is the program's own model, which
    comes from the deployment — there is no reading of "mine and the platform's" that
    does not silently drop one of them."""
    with pytest.raises(ValueError) as caught:
        _config({optimization.DEFAULT_LM_BINDING: "openai/gpt-4o"})
    assert optimization.DEFAULT_LM_BINDING in str(caught.value)


def test_the_reserved_name_is_refused_here_as_well_as_at_the_server():
    """Both refuse, and neither is redundant. The server has to, because a hand-written
    request never passes through this module; this layer does too, because it is the
    cheap place — a corrected line now against a dispatch rejected after the bundle has
    been built and uploaded.

    Pinned because "the server already checks it" is exactly the argument that deletes
    the cheap half.
    """
    assert optimization.DEFAULT_LM_BINDING == "default-lm"


def test_an_object_that_names_no_model_says_so():
    """Duck-typed rather than ``isinstance``-checked — this module never imports dspy at
    scope — so the failure has to be an argument error naming the entry that was wrong."""
    with pytest.raises(ValueError, match=r"lms\['critic'\]"):
        _config({"critic": object()})


def test_a_binding_with_no_name_is_refused():
    """A nameless binding is an authority nothing can select, and the name is the whole of
    what crosses the sandbox boundary as a choice."""
    with pytest.raises(ValueError, match="non-empty string"):
        _config({"": "openai/gpt-4o"})


def test_a_name_padded_with_whitespace_is_refused_by_name():
    """The cheap half of the diagnostic. Every layer below the SDK trims, so a padded name
    is resolved, granted, minted for and served consistently under its trimmed spelling —
    and the only thing left wrong is the author's own ``lms[" critic"]`` in the metric,
    which raises mid-run against a set whose entries look identical to what they typed.
    Refused here, before the bundle is built, it costs one corrected line."""
    with pytest.raises(ValueError, match="padded with whitespace"):
        _config({" critic": "openai/gpt-4o"})
    with pytest.raises(ValueError, match="padded with whitespace"):
        _config({"critic\t": "openai/gpt-4o"})


def test_a_padded_refusal_names_both_spellings():
    """What the author has to see to fix it: what they typed, and what the wire would have
    used. A refusal that names only one of the two leaves them comparing two strings that
    print identically."""
    with pytest.raises(ValueError, match=r"\' critic\'.*\'critic\'"):
        _config({" critic": "openai/gpt-4o"})


def test_a_name_that_is_only_whitespace_has_no_name():
    """Not the padding refusal — there is no name under the padding to declare instead, so
    this is the nameless-binding case and says so."""
    with pytest.raises(ValueError, match="non-empty string"):
        _config({"   ": "openai/gpt-4o"})


def test_a_refused_binding_does_not_reach_the_config():
    """Nothing partial: the map is built whole and assigned once, so a caught ValueError
    cannot leave a run declaring half of what its author wrote."""
    config: dict = {}
    with pytest.raises(ValueError):
        optimization._lms_config(config, {"ok": "openai/gpt-4o", "critic": _LM("openai/gpt-4o", api_key="sk")})
    assert config == {}


def test_nothing_declared_leaves_the_config_untouched():
    """The ordinary run declares nothing, and a run that declares nothing must not send an
    empty declaration: the dispatch would project it into a grant and a token list of no
    members, which is a run saying something its author did not mean."""
    assert _config(None) == {}
    assert _config({}) == {}


def test_lms_in_config_beside_the_argument_is_refused():
    """The same "said it twice" refusal the budget makes. Two answers to one question, and
    silently picking either is a run the caller did not ask for."""
    with pytest.raises(ValueError, match="both as an argument and in config"):
        _config({"critic": "openai/gpt-4o"}, base={"lms": {"critic": {"model": "openai/gpt-4o"}}})


def test_a_config_written_by_hand_is_left_alone():
    """The argument is the affordance, not the only door. A caller who wrote the wire shape
    themselves and passed no ``lms=`` keeps it — this function forwards, it does not
    validate someone else's map."""
    written = {"lms": {"critic": {"model": "openai/gpt-4o"}}}
    assert _config(None, base=written) == written


def test_something_that_is_not_a_mapping_says_so():
    """A list of LMs is the shape a caller reaches for when they have not yet noticed the
    names are the point."""
    with pytest.raises(ValueError, match="mapping"):
        _config(["openai/gpt-4o"])


def test_the_declaration_shape_matches_the_specification():
    """The wire shape is the contract's ``LmDeclaration``, and this SDK is one of the
    implementations that restates it. What the schema says that this test therefore pins:
    ``model`` is required — the only thing a nameless binding could fall back to is the
    program's own model, the silent substitution the whole mechanism exists to delete —
    and ``additionalProperties: false``, so a key this layer invented would be a 400
    rather than a field somebody's worker quietly ignores.

    ``protocol`` and ``credential`` are serve's to read: serve resolves the binding's
    credential from them, checks its protocol, and forwards the rest of the entry."""
    spec = pathlib.Path(__file__).parents[2] / "docs" / "worker-api.yaml"
    schemas = yaml.safe_load(spec.read_text())["components"]["schemas"]
    declaration = schemas["LmDeclaration"]

    emitted = _config({"critic": _LM("openai/gpt-4o", max_tokens=4000)})["lms"]["critic"]
    assert set(emitted) - {"protocol", "credential"} <= set(declaration["properties"])
    assert set(declaration["required"]) <= set(emitted)
    assert declaration["additionalProperties"] is False
    assert set(schemas["GepaConfig"]["properties"]["lms"]["additionalProperties"].values()) == {
        "#/components/schemas/LmDeclaration"
    }


def test_a_metric_that_asks_for_the_bindings_passes_dspys_check():
    """The kernel passes ``lms`` by keyword, and ``dspy.GEPA`` binds five positional
    arguments, so a sixth ``lms`` parameter with a default passes the check unchanged."""

    def judging(gold, pred, trace, pred_name, pred_trace, lms=None):
        return lms["critic"]

    optimization._check_metric_arity(judging)


def test_a_metric_taking_the_bindings_keyword_only_passes_dspys_check():
    """``*`` before ``lms`` is a shape a careful author writes, and the kernel passes the
    bindings by keyword either way."""

    def judging(gold, pred, trace, pred_name, pred_trace, *, lms=None):
        return lms["critic"]

    optimization._check_metric_arity(judging)


def test_a_metric_requiring_the_bindings_is_refused_as_dspy_refuses_it():
    """``dspy.GEPA`` binds five arguments and nothing else, so an ``lms`` with no default
    fails its check. The SDK refuses it the same way."""

    def judging(gold, pred, trace, pred_name, pred_trace, lms):
        return lms["critic"]

    with pytest.raises(TypeError, match="GEPA metric must accept five arguments"):
        optimization._check_metric_arity(judging)
