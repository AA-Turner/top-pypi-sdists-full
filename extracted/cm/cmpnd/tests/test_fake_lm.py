"""Unit tests for the deterministic fake LM provider (CMP-255).

Fully in-process — no backend, no network, no third-party provider. Proves the
fake routes through litellm/dspy and returns adapter-parseable, deterministic
output with well-formed token usage.
"""

from __future__ import annotations

import dspy
import litellm
import pytest

from tests.e2e import fake_lm

_CHAT_SYSTEM_PROMPT = (
    "Your input fields are:\n1. `question` (str):\n\n"
    "Your output fields are:\n1. `answer` (str):\n\n"
    "All interactions will be structured as follows:\n\n"
    "[[ ## question ## ]]\n{question}\n\n[[ ## answer ## ]]\n{answer}\n\n[[ ## completed ## ]]"
)


@pytest.fixture(autouse=True)
def _register_fake():
    """Register the fake and restore the provider map afterwards."""
    saved = list(litellm.custom_provider_map)
    fake_lm.register()
    yield
    litellm.custom_provider_map = saved


def _messages(system: str = _CHAT_SYSTEM_PROMPT, user: str = "What is the capital of France?"):
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


class TestFieldParsing:
    def test_declared_output_fields_single(self):
        assert fake_lm.declared_output_fields(_messages()) == ["answer"]

    def test_declared_output_fields_multiple(self):
        system = (
            "Your output fields are:\n"
            "1. `reasoning` (str):\n"
            "2. `answer` (str):\n"
            "3. `confidence` (float):\n\n"
            "All interactions..."
        )
        assert fake_lm.declared_output_fields([{"role": "system", "content": system}]) == [
            "reasoning",
            "answer",
            "confidence",
        ]

    def test_declared_output_fields_fallback(self):
        assert fake_lm.declared_output_fields([{"role": "user", "content": "hi"}]) == ["answer"]

    def test_an_input_value_reads_from_either_adapters_format(self):
        assert fake_lm.input_value("[[ ## question ## ]]\nWhere?\n\n[[ ## other ## ]]\nx", "question") == "Where?"
        assert fake_lm.input_value("<question>\nWhere?\n</question>\n\n<other>\nx\n</other>", "question") == "Where?"
        assert fake_lm.input_value("no fields here", "question") is None


class TestRLMResponder:
    def test_the_iteration_is_read_in_either_dspys_form(self):
        respond = fake_lm.rlm_responder(["print(1)", "print(2)"], answer="done")
        for iteration in ("2", "2/5"):
            messages = _messages(user=f"[[ ## iteration ## ]]\n{iteration}\n\n")
            assert respond(messages, ["reasoning", "code"])["code"] == "```python\nprint(2)\n```"


class TestXMLPrompts:
    def test_an_xml_prompt_is_answered_in_tags(self):
        system = (
            "Your output fields are:\n1. `answer` (str):\n"
            "All interactions will be structured in the following way.\n\n<answer>\n{answer}\n</answer>\n"
        )
        resp = litellm.completion(model=fake_lm.FAKE_MODEL, messages=_messages(system=system))
        assert resp.choices[0].message.content == "<answer>\nfake\n</answer>"

    def test_a_predict_parses_the_answer_under_either_adapter(self):
        for adapter in (dspy.ChatAdapter(), dspy.XMLAdapter()):
            with dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False), adapter=adapter):
                assert dspy.Predict("question -> answer")(question="Where?").answer == "fake"


class TestLiteLLMRouting:
    def test_completion_routes_in_process(self):
        resp = litellm.completion(model=fake_lm.FAKE_MODEL, messages=_messages())
        content = resp.choices[0].message.content
        # Adapter-parseable envelope with the declared field filled.
        assert "[[ ## answer ## ]]" in content
        assert "[[ ## completed ## ]]" in content
        # litellm strips the provider prefix before dispatching to the handler.
        assert resp.model == "echo"

    def test_usage_is_well_formed(self):
        resp = litellm.completion(model=fake_lm.FAKE_MODEL, messages=_messages())
        usage = resp.usage
        assert usage.prompt_tokens > 0
        assert usage.completion_tokens > 0
        assert usage.total_tokens == usage.prompt_tokens + usage.completion_tokens

    def test_multi_field_signature_all_filled(self):
        system = (
            "Your output fields are:\n1. `reasoning` (str):\n2. `answer` (str):\n\n"
            "[[ ## reasoning ## ]]\n{reasoning}\n\n[[ ## answer ## ]]\n{answer}\n\n[[ ## completed ## ]]"
        )
        resp = litellm.completion(model=fake_lm.FAKE_MODEL, messages=_messages(system=system))
        content = resp.choices[0].message.content
        assert "[[ ## reasoning ## ]]" in content
        assert "[[ ## answer ## ]]" in content

    @pytest.mark.asyncio
    async def test_acompletion_routes(self):
        resp = await litellm.acompletion(model=fake_lm.FAKE_MODEL, messages=_messages())
        assert "[[ ## answer ## ]]" in resp.choices[0].message.content

    def test_custom_responder(self):
        litellm.custom_provider_map = [
            it for it in litellm.custom_provider_map if it.get("provider") != fake_lm.PROVIDER
        ]
        fake_lm.register(responder=lambda messages, fields: {f: "Paris" for f in fields})
        resp = litellm.completion(model=fake_lm.FAKE_MODEL, messages=_messages())
        assert "Paris" in resp.choices[0].message.content


class TestDspyIntegration:
    """The path that matters for e2e: dspy.Predict over the fake, parsed cleanly."""

    def test_predict_parses_single_field(self):
        with dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)):
            pred = dspy.Predict("question -> answer")(question="What is the capital of France?")
        assert pred.answer == "fake"

    def test_predict_parses_multi_field(self):
        with dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)):
            pred = dspy.Predict("context, question -> answer, confidence")(
                context="France is a country.", question="What is its capital?"
            )
        assert pred.answer == "fake"
        assert pred.confidence == "fake"

    def test_register_is_idempotent(self):
        fake_lm.register()
        fake_lm.register()
        entries = [it for it in litellm.custom_provider_map if it.get("provider") == fake_lm.PROVIDER]
        assert len(entries) == 1


class TestReactResponder:
    """The tool-selection twin's e2e side: the fake drives ReAct to call a tool."""

    def test_react_invokes_tool_then_finishes(self):
        calls: list[str] = []

        def lookup_capital(country: str) -> str:
            """Look up the capital of a country."""
            calls.append(country)
            return "Reykjavik"

        fake_lm.register(responder=fake_lm.react_responder("lookup_capital", {"country": "Iceland"}))
        with dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)):
            react = dspy.ReAct("question -> answer", tools=[lookup_capital], max_iters=3)
            pred = react(question="What is the capital of Iceland?")

        # The tool actually ran in-process (deterministically), and ReAct finished.
        assert calls == ["Iceland"]
        assert hasattr(pred, "answer")
