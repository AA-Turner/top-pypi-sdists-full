"""One list names an LM's credential arguments, and every reader honours all of it.

``helpers.CREDENTIAL_LM_KWARGS`` holds ``api_key`` and LiteLLM's other credential
arguments. ``cmpnd deploy FILE``'s import check refuses a bundle whose import built an
LM with one set, ``cmpnd.Client.optimize_deployment`` refuses an LM carrying one, and the
span callback strips them from an LM call's inputs. ``cmpnd.Client.deploy_program`` ships
source that names none of them, whatever the live LM holds.
"""

from __future__ import annotations

import ast

import pytest

from cmpnd import authored, helpers, optimization, packaging
from cmpnd.trace_lifecycle import OpenSpan

from .test_optimize_reflection_lm import _LM

dspy = pytest.importorskip("dspy")


@pytest.fixture(autouse=True)
def _no_trace_outlives_a_test():
    """A span test opens a trace in this thread's context, so the context is cleared after
    every test, as ``test_callback.py`` does, or a later test's spans nest under it."""
    yield
    from cmpnd import clear_context
    from cmpnd.exporter import shutdown_exporter

    clear_context()
    shutdown_exporter()


SECRET = "test-credential-never-export"


def _check(source: str, **extra: str) -> authored.PreparedSource:
    return authored.prepare_stdin(source, api_key="test-key", endpoint="https://example.test", **extra)


class TestTheList:
    def test_it_names_the_credential_arguments_and_no_address(self):
        listed = set(helpers.CREDENTIAL_LM_KWARGS)
        assert {"api_key", "aws_secret_access_key", "aws_session_token", "vertex_credentials"} <= listed
        assert {"azure_ad_token", "api_secret"} <= listed
        assert not {"api_base", "base_url"} & listed

    def test_no_credential_argument_is_copyable(self):
        """Span attributes and deployed source copy only SAFE_LM_KWARGS, so the two lists
        must never share a name."""
        assert not set(helpers.CREDENTIAL_LM_KWARGS) & helpers.SAFE_LM_KWARGS

    def test_an_unset_field_is_not_a_credential(self):
        assert helpers.credential_fields({"api_key": None, "aws_session_token": "", "temperature": 0}) == []


class TestImportCheck:
    def test_a_literal_api_key_is_refused_naming_module_model_and_field(self):
        source = (
            "import dspy\n"
            f"lm = dspy.LM('openai/gpt-4o-mini', api_key={SECRET!r})\n"
            "program = dspy.Predict('q -> a', lm=lm)\n"
        )
        with pytest.raises(authored.SourceCheckError) as refused:
            _check(source)
        message = str(refused.value)
        assert "module 'program'" in message
        assert "'openai/gpt-4o-mini'" in message
        assert "api_key" in message
        assert 'os.environ.get("OPENAI_API_KEY")' in message
        assert "cmpnd providers add" in message
        assert SECRET not in message

    def test_a_key_loaded_from_a_bundled_env_file_is_refused(self, tmp_path):
        (tmp_path / ".env").write_text(f"OPENAI_API_KEY={SECRET}\n")
        source = tmp_path / "program.py"
        source.write_text(
            "import os\n"
            "from pathlib import Path\n"
            "import dspy\n"
            "for line in (Path(__file__).parent / '.env').read_text().splitlines():\n"
            "    name, _, value = line.partition('=')\n"
            "    os.environ[name] = value\n"
            "dspy.configure(lm=dspy.LM('openai/gpt-4o-mini', api_key=os.environ.get('OPENAI_API_KEY')))\n"
            "program = dspy.Predict('q -> a')\n"
        )
        with pytest.raises(authored.SourceCheckError) as refused:
            authored.prepare_file(
                source, includes=[tmp_path / ".env"], api_key="test-key", endpoint="https://example.test"
            )
        assert "api_key" in str(refused.value)
        assert SECRET not in str(refused.value)

    def test_an_aws_secret_access_key_is_refused(self):
        source = (
            "import dspy\n"
            f"lm = dspy.LM('bedrock/us.amazon.nova-micro-v1:0', aws_secret_access_key={SECRET!r})\n"
            "program = dspy.Predict('q -> a', lm=lm)\n"
        )
        with pytest.raises(authored.SourceCheckError) as refused:
            _check(source)
        message = str(refused.value)
        assert "aws_secret_access_key" in message
        assert 'aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY")' in message
        assert SECRET not in message

    def test_an_lm_a_helper_module_builds_is_named_by_that_module(self, tmp_path):
        (tmp_path / "models.py").write_text(f"import dspy\nlm = dspy.LM('openai/gpt-4o-mini', api_key={SECRET!r})\n")
        source = tmp_path / "program.py"
        source.write_text("import dspy\nfrom models import lm\nprogram = dspy.Predict('q -> a', lm=lm)\n")
        with pytest.raises(authored.SourceCheckError, match="module 'models'"):
            authored.prepare_file(
                source, includes=[tmp_path / "models.py"], api_key="test-key", endpoint="https://example.test"
            )

    def test_an_lm_a_factory_builds_is_checked(self):
        source = (
            "import dspy\n"
            "def program():\n"
            f"    return dspy.Predict('q -> a', lm=dspy.LM('openai/gpt-4o-mini', api_key={SECRET!r}))\n"
        )
        with pytest.raises(authored.SourceCheckError, match="api_key"):
            _check(source)

    def test_a_key_read_with_environ_get_passes(self):
        """The getting-started form: the check and the kernel hold no environment, so the
        key is None there, and the laptop run keeps it."""
        prepared = _check(
            "import os\nimport dspy\n"
            "dspy.configure(lm=dspy.LM('openai/gpt-4o-mini', api_key=os.environ.get('OPENAI_API_KEY'), "
            "api_base='https://gw.example.test/v1'))\n"
            "program = dspy.Predict('q -> a')\n"
        )
        assert prepared.facts.model == "openai/gpt-4o-mini"

    def test_an_optimize_file_is_checked_too(self):
        source = (
            "import dspy\n"
            f"dspy.configure(lm=dspy.LM('openai/gpt-4o-mini', api_key={SECRET!r}))\n"
            "program = dspy.Predict('question -> answer')\n"
            "def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):\n"
            "    return dspy.Prediction(score=1.0, feedback='ok')\n"
            "trainset = [dspy.Example(question='q', answer='a').with_inputs('question')]\n"
            "valset = trainset\n"
        )
        with pytest.raises(authored.SourceCheckError) as refused:
            authored.prepare_optimize_stdin(
                source, optimizer="gepa", api_key="test-key", endpoint="https://example.test"
            )
        assert "api_key" in str(refused.value)
        assert SECRET not in str(refused.value)


class TestOptimizeRefusal:
    @pytest.mark.parametrize("field", helpers.CREDENTIAL_LM_KWARGS)
    def test_every_listed_field_is_refused_on_a_bound_lm(self, field):
        with pytest.raises(ValueError, match=field):
            optimization._lms_config({}, {"critic": _LM("openai/gpt-4o", **{field: SECRET})})

    @pytest.mark.parametrize("field", ["api_base", "base_url"])
    def test_an_address_passes_and_is_not_sent(self, field):
        config: dict[str, object] = {}
        optimization._lms_config(config, {"critic": _LM("openai/gpt-4o", **{field: "https://gw.example.test"})})
        assert "gw.example.test" not in str(config)

    def test_the_refusal_names_the_sealing_and_the_get_line(self):
        with pytest.raises(ValueError) as refused:
            optimization._reflection_config({}, _LM("openai/gpt-5", api_key=SECRET))
        assert "cmpnd providers add NAME --type openai" in str(refused.value)
        assert "client.get_provider(NAME)" in str(refused.value)
        assert SECRET not in str(refused.value)


class TestSpanCallback:
    def test_every_listed_name_is_stripped_from_an_lm_calls_span(self):
        from cmpnd import callback

        listed = {field: f"{SECRET}-{field}" for field in helpers.CREDENTIAL_LM_KWARGS}
        lm = dspy.LM("openai/gpt-4o-mini", **listed)
        handler = callback.CmpndCallback(capture_prompts=True)
        handler.on_lm_start(
            "call-1",
            lm,
            {"prompt": "hello", "messages": None, "kwargs": dict(listed, temperature=0.1), **listed},
        )
        span = handler._call_id_to_span["call-1"]
        assert isinstance(span, OpenSpan)
        rendered = repr(span.attributes) + repr(span.inputs)
        for field, value in listed.items():
            assert value not in rendered, field
        assert span.inputs["prompt"] == "hello"

    def test_a_typed_requests_options_lose_their_credentials(self):
        """An LM called with an lm15 ``Request`` gets its client settings as ``options``."""
        from cmpnd import callback

        listed = {field: f"{SECRET}-{field}" for field in helpers.CREDENTIAL_LM_KWARGS}
        headers = {"Authorization": f"Bearer {SECRET}", "X-Title": "app"}
        handler = callback.CmpndCallback(capture_prompts=True)
        handler.on_lm_start(
            "call-1",
            dspy.LM("openai/gpt-4o-mini"),
            {
                "prompt": {"model": "openai/gpt-4o-mini", "messages": [], "system": "Answer."},
                "options": dict(listed, headers=headers, extra_headers=headers, temperature=0.1),
                "cache": None,
                "rollout_id": None,
            },
        )
        span = handler._call_id_to_span["call-1"]
        assert isinstance(span, OpenSpan)
        rendered = repr(span.attributes) + repr(span.inputs)
        assert SECRET not in rendered
        assert span.inputs["options"] == {
            "headers": {"X-Title": "app"},
            "extra_headers": {"X-Title": "app"},
            "temperature": 0.1,
        }


# Headers a gateway or provider reads a key from, written out here rather than derived
# from the rule under test, and headers that carry none.
CREDENTIAL_HEADERS = [
    "Authorization",
    "Proxy-Authorization",
    "x-api-key",
    "api-key",
    "x-goog-api-key",
    "Ocp-Apim-Subscription-Key",
    "X-Auth-Token",
]
PLAIN_HEADERS = ["HTTP-Referer", "X-Title", "User-Agent", "Content-Type"]


class TestCredentialHeaders:
    @pytest.mark.parametrize("holder", ["extra_headers", "headers"])
    @pytest.mark.parametrize("header", CREDENTIAL_HEADERS)
    def test_a_header_that_carries_a_key_is_a_credential(self, holder, header):
        assert helpers.credential_fields({holder: {header: SECRET}}) == [f"{holder}[{header!r}]"]

    @pytest.mark.parametrize("header", PLAIN_HEADERS)
    def test_a_plain_header_is_not(self, header):
        assert helpers.credential_fields({"extra_headers": {header: "cmpnd"}}) == []

    def test_an_unset_header_is_not_a_credential(self):
        assert helpers.credential_fields({"extra_headers": {"Authorization": None}}) == []

    def test_the_import_check_refuses_a_bearer_header_with_advice_that_parses(self):
        source = (
            "import dspy\n"
            f"headers = {{'Authorization': 'Bearer {SECRET}', 'X-Title': 'app'}}\n"
            "lm = dspy.LM('openai/gpt-4o-mini', extra_headers=headers)\n"
            "program = dspy.Predict('q -> a', lm=lm)\n"
        )
        with pytest.raises(authored.SourceCheckError) as refused:
            _check(source)
        message = str(refused.value)
        assert "extra_headers['Authorization']" in message
        assert SECRET not in message
        advice = message.split(", as ", 1)[1].split(" else None.", 1)[0] + " else None"
        ast.parse(advice)

    def test_optimize_refuses_a_header_key(self):
        with pytest.raises(ValueError, match="x-api-key"):
            optimization._lms_config({}, {"critic": _LM("openai/gpt-4o", extra_headers={"x-api-key": SECRET})})

    def test_the_span_keeps_plain_headers_and_drops_keys(self):
        from cmpnd import callback

        headers = {"Authorization": f"Bearer {SECRET}", "x-api-key": SECRET, "X-Title": "app"}
        lm = dspy.LM("openai/gpt-4o-mini", extra_headers=headers)
        handler = callback.CmpndCallback(capture_prompts=True)
        handler.on_lm_start(
            "call-1",
            lm,
            {"prompt": "hello", "messages": None, "kwargs": {"extra_headers": headers}, "headers": headers},
        )
        span = handler._call_id_to_span["call-1"]
        assert isinstance(span, OpenSpan)
        rendered = repr(span.attributes) + repr(span.inputs)
        assert SECRET not in rendered
        assert "X-Title" in rendered


class TestGeneratedBundle:
    def test_a_live_lm_holding_a_key_ships_source_that_names_none(self):
        lm = dspy.LM(
            "openai/gpt-4o-mini",
            temperature=0.2,
            api_key=SECRET,
            aws_secret_access_key=SECRET,
            api_base="https://gw.example.test/v1",
        )
        with dspy.context(lm=lm):
            files = packaging.generate_program_files(dspy.Predict("question -> answer"))
        source = files.entrypoint + files.program + files.state
        assert SECRET not in source
        for field in helpers.CREDENTIAL_LM_KWARGS:
            assert f"{field}=" not in source
        assert "temperature=0.2" in source


class TestEnvironmentReads:
    """A key read with ``os.environ[...]`` at module scope fails legibly where no key exists.

    The hosted kernel's environment holds only ``CMPND_SANDBOX=1``, and the import check's
    holds no key either. Both name the variable and point at ``os.environ.get(...)``, from
    the helpers here, which the kernel's vendored SDK carries.
    """

    def test_an_environ_lookup_names_its_variable(self, monkeypatch):
        import os

        monkeypatch.delenv("LUNAROUTE_API_KEY", raising=False)
        with pytest.raises(KeyError) as raised:
            os.environ["LUNAROUTE_API_KEY"]
        assert helpers.environment_variable_missing(raised.value) == "LUNAROUTE_API_KEY"

    def test_a_key_error_from_a_dict_is_not_an_environment_read(self):
        with pytest.raises(KeyError) as raised:
            {}["LUNAROUTE_API_KEY"]
        assert helpers.environment_variable_missing(raised.value) is None

    def test_the_advice_names_the_variable_and_the_get_form(self):
        advice = helpers.environment_read_advice("LUNAROUTE_API_KEY")
        assert "os.environ['LUNAROUTE_API_KEY']" in advice
        assert "os.environ.get('LUNAROUTE_API_KEY')" in advice
        assert "no provider keys" in advice

    def test_the_import_check_points_at_environ_get(self):
        with pytest.raises(authored.SourceCheckError) as refused:
            _check("import os\nimport dspy\nKEY = os.environ['LUNAROUTE_API_KEY']\nprogram = dspy.Predict('q -> a')\n")
        assert "os.environ.get('LUNAROUTE_API_KEY')" in str(refused.value)
