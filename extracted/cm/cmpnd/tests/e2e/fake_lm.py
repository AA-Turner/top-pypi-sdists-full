"""Deterministic in-process fake LM provider for e2e tests (CMP-255).

Registered as a litellm *custom provider* so dspy/litellm route ``cmpnd-fake/…``
model calls to it **in-process, with zero network I/O** — no third-party
provider, no secrets, no flakiness. See
``docs/plans/2026-06-11-deterministic-e2e-inference.md``.

It is prompt-aware: it reads the declared output fields out of the DSPy
system prompt (the ``Your output fields are:`` block) and answers in the format
the prompt asks for, so the adapter parses it cleanly for *any* signature. That is
a ``[[ ## field ## ]]`` envelope for ChatAdapter, the default before DSPy 3.5, and
``<field>`` tags for XMLAdapter, the default from DSPy 3.5.
It also emits well-formed synthetic token usage so token-accounting assertions
hold.

The same mechanism works inside the executor/optimizer Lambda (a deployed
program whose model is ``cmpnd-fake/…`` routes here), which is why the fake is a
litellm ``CustomLLM`` rather than a hosted OpenAI-compatible service.

This module has **no import-time side effects** — call :func:`register` to wire
it into litellm.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Sequence
from typing import Any

import litellm
import litellm.llms.custom_llm
import litellm.types.utils

#: Reserved provider prefix. Production deploys never use it, so registering the
#: fake is inert outside tests.
PROVIDER = "cmpnd-fake"
MODEL_PREFIX = f"{PROVIDER}/"

#: A model string usable directly as ``dspy.LM(FAKE_MODEL)``.
FAKE_MODEL = f"{PROVIDER}/echo"

# Output-field lines in the ChatAdapter system prompt look like:
#     1. `answer` (str): ...
_OUTPUT_FIELD_RE = re.compile(r"^\s*\d+\.\s+`([^`]+)`", re.MULTILINE)

# DSPy 3.5's ReAct names its final outputs in its instructions:
#     When the final answer is ready, call `submit` with `answer`.
_SUBMIT_FIELDS_RE = re.compile(r"call `submit` with (.+?)\.$", re.MULTILINE)

# XMLAdapter shows each field's placeholder between its tags in the system prompt:
#     <answer>
#     {answer}
#     </answer>
_XML_PLACEHOLDER_RE = re.compile(r"<(\w+)>\n\{\1\}")

#: A responder maps (messages, declared_fields) -> {field: value}. The default
#: fills every declared field with a fixed token; later phases override this to
#: script a ReAct tool trajectory or condition answers on an optimizer footprint.
Responder = Callable[[list[dict[str, Any]], list[str]], dict[str, str]]


def declared_output_fields(messages: Sequence[dict[str, Any]]) -> list[str]:
    """Parse the declared output fields from the ChatAdapter system prompt.

    Mirrors ``fake-provider/cmpnd_fake_provider/app.py:_extract_output_fields``. Falls back to
    ``["answer"]`` when no system prompt / output block is present.
    """
    system = next((m.get("content", "") for m in messages if m.get("role") == "system"), "")
    marker = "Your output fields are:"
    idx = system.find(marker)
    if idx < 0:
        return ["answer"]
    section = system[idx + len(marker) :].split("\n\n", 1)[0]
    return _OUTPUT_FIELD_RE.findall(section) or ["answer"]


def asks_for_xml(messages: Sequence[dict[str, Any]]) -> bool:
    """Whether the prompt comes from XMLAdapter, which wants ``<field>`` tags back."""
    system = next((m.get("content", "") for m in messages if m.get("role") == "system"), "")
    return _XML_PLACEHOLDER_RE.search(system) is not None


def input_value(text: str, field: str) -> str | None:
    """Read one input field's value from a user message in either adapter's format.

    ChatAdapter writes ``[[ ## field ## ]]`` and the value, and XMLAdapter writes
    ``<field>`` and the value and ``</field>``.
    """
    name = re.escape(field)
    match = re.search(rf"\[\[ ## {name} ## \]\]\n(.*?)(?:\n\n|\Z)", text, re.DOTALL) or re.search(
        rf"<{name}>\n?(.*?)\n?</{name}>", text, re.DOTALL
    )
    return match.group(1).strip() if match else None


def _default_responder(messages: list[dict[str, Any]], fields: list[str]) -> dict[str, str]:
    return {field: "fake" for field in fields}


def react_responder(tool_name: str, tool_args: dict[str, Any], answer: str = "fake") -> Responder:
    """A stateful responder that scripts a one-tool ReAct trajectory.

    The e2e side of the tool-selection twin (CMP-255): drives ``dspy.ReAct`` to
    call ``tool_name`` once (so a ``tool`` span is emitted) then ``finish``,
    deterministically — no real model deciding whether to use the tool. ReAct's
    per-iteration signature declares ``next_tool_name``/``next_tool_args``; the
    final extract declares the program's own output fields.

    DSPy 3.5's ReAct declares ``next_thought``/``tool_calls`` instead, and ends the run
    when the model calls its ``submit`` tool with the program's output fields, which
    the system prompt names.

    Construct a fresh responder per test (the call counter is instance state).
    """
    state = {"tool_called": False}

    def respond(messages: list[dict[str, Any]], fields: list[str]) -> dict[str, str]:
        if "tool_calls" in fields:
            if state["tool_called"]:
                system = next((m.get("content", "") for m in messages if m.get("role") == "system"), "")
                match = _SUBMIT_FIELDS_RE.search(system)
                outputs = re.findall(r"`([^`]+)`", match.group(1)) if match else ["answer"]
                call = {"name": "submit", "args": {name: answer for name in outputs}}
                thought = "I have the result."
            else:
                state["tool_called"] = True
                call = {"name": tool_name, "args": tool_args}
                thought = f"I should call {tool_name}."
            return {"next_thought": thought, "tool_calls": json.dumps({"tool_calls": [call]})}
        if "next_tool_name" in fields:
            if state["tool_called"]:
                return {"next_thought": "I have the result.", "next_tool_name": "finish", "next_tool_args": "{}"}
            state["tool_called"] = True
            return {
                "next_thought": f"I should call {tool_name}.",
                "next_tool_name": tool_name,
                "next_tool_args": json.dumps(tool_args),
            }
        return {field: answer for field in fields}

    return respond


def rlm_responder(cells: Sequence[str], answer: str) -> Responder:
    """A stateful responder that scripts a ``dspy.RLM`` code trajectory.

    RLM's per-turn signature declares ``reasoning``/``code``; the model returns a
    ```python block that RLM's real interpreter executes, and the run ends when
    the code calls ``SUBMIT(...)``. This scripts that loop deterministically —
    no real model deciding what code to write — so a real interpreter run
    (``execute`` / ``invoke_tool`` callbacks, `interpreter_execute` spans) can be
    exercised with the fake LM instead of a paid one.

    ``cells`` is the code for iterations 1..N, run in order; after the last cell
    the responder emits ``SUBMIT(answer=...)`` so the run terminates rather than
    burning ``max_iters``. Each code string is wrapped in the ```python fence RLM
    asks for, so pass bare Python. The current iteration is read from the prompt's
    ``iteration`` input, so the trajectory advances on its own.

    The forced-extract turn RLM runs if it never SUBMITs declares the program's
    own output fields instead of ``code``; that turn gets ``answer``.

    Construct a fresh responder per test (the iteration is read from the prompt,
    but keep one responder to one scripted program for clarity).
    """

    def respond(messages: list[dict[str, Any]], fields: list[str]) -> dict[str, str]:
        if "code" not in fields:  # the forced-extract turn asks for the real outputs
            return {field: answer for field in fields}
        last_user = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "")
        # DSPy 3.4 sends the iteration as "2", and DSPy 3.5 as "2/5".
        match = re.match(r"\d+", input_value(last_user, "iteration") or "")
        iteration = int(match.group()) if match else 1
        code = cells[iteration - 1] if iteration <= len(cells) else f"SUBMIT(answer={answer!r})"
        # DSPy 3.5 asks an LM with no native reasoning for a `plan` in place of `reasoning`.
        thought = "plan" if "plan" in fields else "reasoning"
        return {thought: f"step {iteration}", "code": f"```python\n{code}\n```"}

    return respond


def flex_responder(answer: str) -> Responder:
    """A responder that scripts a ``dspy.Flex`` run.

    A Flex runs its ``module_src`` in the real interpreter: one ``execute`` defines
    the module class there, and a second drives its ``forward``. The baseline
    source wraps one ``dspy.Predict`` over the program's signature, so the only LM
    call, which the sandbox sends back to the host, declares the program's own
    output fields. This answers each with ``answer``, so a non-RLM module exercises
    the same real interpreter path (``execute`` callbacks, ``interpreter_execute``
    spans) as ``rlm_responder`` does for RLM. That is the end-to-end proof that the
    interpreter instrumentation is module-independent.
    """

    def respond(messages: list[dict[str, Any]], fields: list[str]) -> dict[str, str]:
        return {field: answer for field in fields}

    return respond


def lift_responder(
    golds: dict[str, str],
    trainset_inputs: set[str],
    input_field: str = "question",
    *,
    wrong_answer: str = "UNKNOWN",
) -> Responder:
    """A responder that scores low at baseline and high once optimized.

    This restores the ``optimized > baseline`` assertion that real-LM variance
    forced us to drop from the optimize-loop tests: the answer is conditioned on
    the optimizer's footprint, so the lift is deterministic.

    The responder answers correctly (returns the gold from ``golds``) when
    *either*:

    - the current input is a **trainset** example (``trainset_inputs``) — this
      breaks ``BootstrapFewShot``'s circularity, since it must see the student
      succeed on a trainset example *without* demos to collect that example as a
      demo; or
    - the prompt already carries **few-shot demos** — i.e. the optimized
      program, which dspy's ChatAdapter renders as one or more extra
      ``(user, assistant)`` pairs before the current user turn (so more than one
      ``user`` message means demos are present, confirmed against dspy 3.2.x).

    Otherwise it returns a fixed ``wrong_answer``. So a bare program scores low
    on the valset (no demos, valset inputs unknown), ``BootstrapFewShot``
    collects demos from the trainset, and the optimized program scores high —
    ``optimized > baseline``, deterministically.

    ``golds`` should map every example's input value (trainset *and* valset) to
    its gold answer; ``input_field`` is the signature's input field name, used to
    pull the current input value out of the last user message.
    """

    def respond(messages: list[dict[str, Any]], fields: list[str]) -> dict[str, str]:
        user_messages = [m for m in messages if m.get("role") == "user"]
        has_demos = len(user_messages) > 1
        last_user = user_messages[-1].get("content", "") if user_messages else ""
        value = input_value(last_user, input_field) or ""

        if value in trainset_inputs or has_demos:
            answer = golds.get(value, wrong_answer)
        else:
            answer = wrong_answer
        return {field: answer for field in fields}

    return respond


def render_envelope(values: dict[str, str], *, xml: bool = False) -> str:
    """Render an adapter-parseable answer: ``<field>`` tags or a ``[[ ## field ## ]]`` envelope."""
    if xml:
        return "\n\n".join(f"<{field}>\n{value}\n</{field}>" for field, value in values.items())
    parts = [f"[[ ## {field} ## ]]\n{value}" for field, value in values.items()]
    parts.append("[[ ## completed ## ]]")
    return "\n\n".join(parts)


def _usage(messages: Sequence[dict[str, Any]], content: str) -> litellm.Usage:
    """Deterministic, well-formed token usage (total == prompt + completion)."""
    prompt_tokens = sum(len(str(m.get("content", "")).split()) for m in messages) or 1
    completion_tokens = max(1, len(content.split()))
    return litellm.Usage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
    )


class FakeLLM(litellm.llms.custom_llm.CustomLLM):
    """A litellm custom provider returning deterministic, adapter-parseable output.

    Pass a ``responder`` to script richer behavior (tool trajectories, optimizer
    -conditioned answers); the default fills each declared field with ``"fake"``.
    """

    def __init__(self, responder: Responder | None = None) -> None:
        super().__init__()
        self._responder = responder or _default_responder

    def _build(
        self, model: str, messages: list[dict[str, Any]], model_response: litellm.types.utils.ModelResponse
    ) -> litellm.types.utils.ModelResponse:
        fields = declared_output_fields(messages)
        values = self._responder(messages, fields)
        content = render_envelope(values, xml=asks_for_xml(messages))

        choice = model_response.choices[0]
        choice.message.content = content
        choice.finish_reason = "stop"
        model_response.model = model
        model_response.created = int(time.time())
        # `usage` is a valid ModelResponse constructor field but the type stub
        # doesn't expose it as a settable attribute; litellm sets it by mutation,
        # so we do too (via setattr to stay clear of the stub gap).
        setattr(model_response, "usage", _usage(messages, content))
        return model_response

    def completion(self, *args: Any, **kwargs: Any) -> litellm.types.utils.ModelResponse:  # noqa: D102 - litellm contract
        model = kwargs["model"]
        messages = kwargs["messages"]
        model_response = kwargs["model_response"]
        return self._build(model, messages, model_response)

    async def acompletion(self, *args: Any, **kwargs: Any) -> litellm.types.utils.ModelResponse:  # noqa: D102 - litellm contract
        model = kwargs["model"]
        messages = kwargs["messages"]
        model_response = kwargs["model_response"]
        return self._build(model, messages, model_response)


def register(responder: Responder | None = None) -> FakeLLM:
    """Register (or replace) the fake provider in ``litellm.custom_provider_map``.

    Idempotent: replaces any prior ``cmpnd-fake`` entry. Returns the handler.
    """
    handler = FakeLLM(responder=responder)
    others = [item for item in litellm.custom_provider_map if item.get("provider") != PROVIDER]
    litellm.custom_provider_map = others + [{"provider": PROVIDER, "custom_handler": handler}]
    return handler
