"""``optimize(reflection_lm=…)`` — what a caller says about the reflecting model, and
what reaches the wire.

The defect this closes: the parameter took a model NAME, so a caller who built the
``dspy.LM`` that upstream GEPA and this SDK's own ``TrackedGEPA`` both take had every
character of it discarded. Sampling on that object is not decoration — GEPA's proposer
parses a new instruction out of a fenced block, and a caller who sized ``max_tokens``
for their program was sizing exactly the thing that gets truncated.

These tests never reach the network: ``_reflection_config`` runs before
``configuration.require_config()``, which is the whole point of refusing here.
"""

from __future__ import annotations

import pathlib

import pytest
import yaml

from cmpnd import optimization


class _LM:
    """A ``dspy.LM`` as this module sees one: a ``.model``, live ``.kwargs``, and a
    ``dump_state()`` that reports reconstruction state with the API key stripped —
    which is dspy's own documented behaviour and the reason the credential check reads
    ``kwargs`` rather than the state."""

    def __init__(self, model, **kwargs):
        self.model = model
        self.kwargs = kwargs

    def dump_state(self):
        return {
            "_dspy_lm_class": "dspy.clients.lm.LM",
            "model": self.model,
            "model_type": "chat",
            "cache": True,
            "num_retries": 3,
            **{k: v for k, v in self.kwargs.items() if k != "api_key"},
        }


def _config(reflection_lm):
    config: dict = {}
    optimization._reflection_config(config, reflection_lm)
    return config


def test_a_bare_model_name_is_still_a_model_name():
    """The cheap path stays cheap: a string means an LM with no sampling of its own,
    and adds no ``reflection_sampling`` for the reflecting tier to merge."""
    assert _config("openai/gpt-4o") == {"reflection_model": "openai/gpt-4o"}


def test_an_lm_travels_as_its_name_and_its_sampling():
    """Two keys, because two layers want two different facts: serve resolves a
    credential from the name, and only the reflecting tier reads the sampling."""
    config = _config(_LM("openai/gpt-4o", max_tokens=32000, temperature=0.7))
    assert config == {
        "reflection_model": "openai/gpt-4o",
        "reflection_sampling": {"max_tokens": 32000, "temperature": 0.7},
    }


def test_an_lm_with_no_sampling_carries_none():
    """``dump_state()`` reports reconstruction state — ``cache``, ``num_retries``,
    ``model_type``, a class marker — and none of it is sampling. An allow-list at the
    point of extraction is what keeps a field dspy adds next from travelling by
    default."""
    assert _config(_LM("openai/gpt-4o")) == {"reflection_model": "openai/gpt-4o"}


def test_the_whole_shared_vocabulary_travels():
    """Not just the two keys the reflecting tier used to hardcode. The list is
    ``credentialed-egress``'s (``internal/outbound/body.go``), because that is the
    layer that actually talks to providers — narrowing tighter here is what silently
    deletes a caller's ``top_p``."""
    asked = {key: 1 for key in optimization.SAMPLING_KEYS}
    config = _config(_LM("openai/gpt-4o", **asked))
    assert config["reflection_sampling"] == asked


def test_a_key_on_the_lm_is_refused():
    """Refused, not dropped: a run spends only sealed credentials, so a key set here is
    discarded, and a caller who passes one should learn that before paying for the run
    rather than after."""
    with pytest.raises(ValueError, match="api_key"):
        _config(_LM("openai/gpt-4o", api_key="x"))


@pytest.mark.parametrize("key", ["api_base", "base_url"])
def test_an_address_on_the_lm_passes_and_is_not_sent(key):
    """An address serves the laptop run. Hosted, a call goes to the credential's address,
    so the address never reaches the wire."""
    assert _config(_LM("openai/gpt-4o", **{key: "https://gw.example.test/v1"})) == {"reflection_model": "openai/gpt-4o"}


def test_the_refusal_names_the_commands_that_fix_it():
    """A refusal that only says what is wrong leaves the caller to find the fix. The
    preset is read off their own model, so the line is one they can run."""
    with pytest.raises(ValueError) as caught:
        _config(_LM("fireworks_ai/accounts/fireworks/models/glm-5p2", api_key="fw-mine"))

    message = str(caught.value)
    assert "cmpnd providers add NAME --type fireworks_ai" in message
    assert "provider=client.get_provider(NAME)" in message
    assert "fw-mine" not in message


def test_a_credential_is_refused_even_though_dump_state_hides_it():
    """The check reads the LIVE kwargs. dspy's ``dump_state`` documents itself as
    excluding API keys, so a check reading the state would pass every LM that actually
    holds one — the exact case worth refusing."""
    lm = _LM("openai/gpt-4o", api_key="sk-real")
    assert "api_key" not in lm.dump_state()
    with pytest.raises(ValueError, match="api_key"):
        _config(lm)


def test_a_refused_credential_does_not_reach_the_config():
    """Nothing partial: the refusal happens before either key is written, so a caught
    ValueError cannot leave a half-configured run behind."""
    config: dict = {}
    with pytest.raises(ValueError):
        optimization._reflection_config(config, _LM("openai/gpt-4o", api_key="sk-real"))
    assert config == {}


def test_an_object_that_names_no_model_says_so():
    """Duck-typed rather than ``isinstance``-checked — this module never imports dspy
    at scope — so the failure has to be an argument error naming what was missing."""
    with pytest.raises(ValueError, match="reflection_lm"):
        _config(object())


def test_the_sampling_vocabulary_matches_the_specification():
    """The list lives in four implementations, so the shapes must not drift. The
    specification is `SamplingParameters` in `docs/worker-api.yaml`, and the copy that
    faces the provider is `credentialed-egress`'s `sampling`
    (`internal/outbound/body.go`). Narrower HERE is the bug worth guarding: a key this
    layer drops is one no later layer can pass on."""
    spec = pathlib.Path(__file__).parents[2] / "docs" / "worker-api.yaml"
    schemas = yaml.safe_load(spec.read_text())["components"]["schemas"]

    assert set(optimization.SAMPLING_KEYS) == set(schemas["SamplingParameters"]["properties"])


def test_nothing_named_leaves_the_config_untouched():
    """serve refuses a gepa run naming no reflection model (422) and this layer does
    not pre-empt that verdict: the budget check is what fires first here, and the
    server's own sentence is what a caller should hear."""
    assert _config(None) == {}


def test_sampling_in_config_beside_an_lm_is_refused():
    """An LM is a statement about sampling even when it makes none, so a ``config``
    entry beside it is two answers to one question — and picking either silently is the
    discard this whole parameter exists to end. Refuse instead, as the budget does."""
    config = {"reflection_sampling": {"max_tokens": 4096}}
    with pytest.raises(ValueError) as excinfo:
        optimization._reflection_config(config, _LM("openai/gpt-4o", temperature=0.7))
    assert "two answers to one question" in str(excinfo.value)


def test_the_refusal_fires_even_when_the_lm_would_have_overwritten_it():
    """Not a stale-value guard that happens to be satisfied whenever the LM has sampling
    of its own: which model's settings the run carries is the same question either way,
    so it is asked before an overwrite could hide it."""
    config = {"reflection_sampling": {"top_p": 0.1}}
    with pytest.raises(ValueError):
        optimization._reflection_config(config, _LM("openai/gpt-4o", top_p=0.9))


def test_a_none_in_config_sampling_travels_as_none():
    """``None`` asks the reflecting tier to drop its own default for that key, so the
    model's default applies. This layer must carry it rather than filter it out as
    "unset", which is what it means everywhere an LM's own state is read."""
    config = {"reflection_sampling": {"max_tokens": None, "temperature": None}}
    optimization._reflection_config(config, "openai/gpt-4o")
    assert config == {
        "reflection_model": "openai/gpt-4o",
        "reflection_sampling": {"max_tokens": None, "temperature": None},
    }


def test_a_model_name_beside_config_sampling_stays_legal():
    """The string path is the one way left to name sampling through ``config``, so it
    keeps working — a name says nothing about sampling and so contradicts nothing."""
    config = {"reflection_sampling": {"max_tokens": 4096}}
    optimization._reflection_config(config, "openai/gpt-4o")
    assert config == {
        "reflection_model": "openai/gpt-4o",
        "reflection_sampling": {"max_tokens": 4096},
    }
