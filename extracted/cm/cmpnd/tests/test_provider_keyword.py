"""``provider=`` names the provider a call spends, and ``credential=`` is its deprecated name.

Each call that takes a provider takes ``provider=``. ``credential=`` still works and warns
with a ``DeprecationWarning`` that names ``provider=``. Passing both is a ``TypeError``,
because two answers to one question would hide which one the call spends.
"""

from __future__ import annotations

import warnings
from unittest import mock

import dspy
import pytest

import cmpnd
from cmpnd import credentials

LUNA = credentials._mint("luna-exec", ("chat_completions", "system_one"), "https://gw.lunaroute.com")
OPENAI = credentials._mint("openai", ("chat_completions",), "https://api.openai.com")


def _sdk() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")


def _program() -> cmpnd.Program:
    return cmpnd.Program("qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-5-mini"))


def _deprecation(where: str) -> str:
    return f"{where}(credential=) is deprecated; pass provider= instead, as in provider=client.get_provider(NAME)."


def _deploy(**kwargs):
    with mock.patch("cmpnd.deployment.deploy_program", autospec=True) as m_deploy:
        _sdk().deploy_program(_program(), **kwargs)
    return m_deploy.call_args.kwargs["credential_name"]


def _optimize(**kwargs):
    with mock.patch("cmpnd.optimization.optimize_deployment", autospec=True) as m_optimize:
        _sdk().optimize_deployment("d_abc", trainset=[], valset=[], metric=None, **kwargs)
    return m_optimize.call_args.kwargs["credential"]


def _continue(**kwargs):
    with mock.patch("cmpnd.optimization.continue_optimization", autospec=True) as m_continue:
        _sdk().continue_optimization("op_abc", max_metric_calls=10, **kwargs)
    return m_continue.call_args.kwargs["credential_name"]


def _calls():
    return [
        ("cmpnd.Client.deploy_program", _deploy, lambda answer: answer == "luna-exec"),
        ("cmpnd.Client.optimize_deployment", _optimize, lambda answer: answer is LUNA),
        ("cmpnd.Client.continue_optimization", _continue, lambda answer: answer == "luna-exec"),
        ("cmpnd.HostedLM", lambda **kw: cmpnd.HostedLM("openai/gpt-5", **kw).credential_name, None),
        ("cmpnd.SystemOne", lambda **kw: cmpnd.SystemOne("lunaroute/djev", **kw).credential_name, None),
    ]


CALLS = {where: (call, check) for where, call, check in _calls()}


@pytest.mark.parametrize("keyword", ["provider", "credential"])
def test_authored_optimization_accepts_the_provider_keyword(keyword):
    from cmpnd import authored, configuration, optimization

    with mock.patch.object(credentials, "name_of", autospec=True, side_effect=RuntimeError("selected")) as chosen:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with pytest.raises(RuntimeError, match="selected"):
                optimization.optimize_authored(
                    mock.create_autospec(authored.PreparedOptimize, instance=True),
                    cfg=configuration.Config(api_key="k"),
                    optimizer="gepa",
                    **{keyword: LUNA},
                )
    assert chosen.call_args.args[0] is LUNA
    assert any("credential=" in str(w.message) for w in caught) == (keyword == "credential")


def test_deploy_bundle_accepts_provider():
    from cmpnd import authored, configuration, deployment

    with (
        mock.patch.object(deployment, "program_for", autospec=True, return_value="p_test"),
        mock.patch.object(deployment, "deploy_bundle_under", autospec=True) as upload,
    ):
        deployment.deploy_bundle(
            b"bundle",
            mock.create_autospec(authored.ProgramFacts, instance=True),
            config=configuration.Config(api_key="k"),
            provider=LUNA,
        )
    assert upload.call_args.kwargs["credential_name"] == "luna-exec"


@pytest.mark.parametrize("where", sorted(CALLS))
def test_provider_names_the_provider_and_does_not_warn(where):
    call, check = CALLS[where]
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        answer = call(provider=LUNA)
    assert (check or (lambda got: got == "luna-exec"))(answer)


@pytest.mark.parametrize("where", sorted(CALLS))
def test_credential_still_names_the_provider_and_warns(where):
    call, check = CALLS[where]
    with pytest.warns(DeprecationWarning) as caught:
        answer = call(credential=LUNA)
    assert (check or (lambda got: got == "luna-exec"))(answer)
    messages = [str(warning.message) for warning in caught]
    assert _deprecation(where) in messages
    [warning] = [w for w in caught if str(w.message) == _deprecation(where)]
    assert warning.filename == __file__


@pytest.mark.parametrize("where", sorted(CALLS))
def test_provider_and_credential_together_are_refused(where):
    call, _ = CALLS[where]
    with pytest.raises(TypeError, match=r"provider= or the deprecated credential=, not both"):
        call(provider=LUNA, credential=OPENAI)


# optimize_deployment refuses a string inside cmpnd.optimization, which the table mocks;
# test_credential_selection.py holds that refusal against the real call.
@pytest.mark.parametrize("where", sorted(set(CALLS) - {"cmpnd.Client.optimize_deployment"}))
def test_a_string_provider_is_refused_with_the_client_line(where):
    call, _ = CALLS[where]
    with pytest.raises(TypeError, match=r"provider=client\.get_provider\('luna-exec'\)"):
        call(provider="luna-exec")


def test_the_wrappers_show_provider_in_their_repr():
    assert repr(cmpnd.HostedLM("openai/gpt-5", provider=OPENAI)) == "cmpnd.HostedLM('openai/gpt-5', provider='openai')"
    assert (
        repr(cmpnd.SystemOne("lunaroute/djev", provider=LUNA))
        == "cmpnd.SystemOne('lunaroute/djev', provider='luna-exec')"
    )
