"""Typed return value and control-flow instructions for builder tools.

A builder tool returns a :class:`ToolResult` describing what the runtime should
act on once the tool finishes: the payload handed back to the LLM
(:attr:`ToolResult.llm_response`) and any control-flow instructions
(:attr:`ToolResult.next`).

Messages and memory writes are deliberately **not** part of the result. They
are side effects performed on the ``ToolContext`` while the tool runs
(``context.send(...)`` and ``context.memory.set(...)``), so a tool that only
sends a message or writes memory returns a bare ``ToolResult()``.

Control-flow instructions run only after the tool's own result is recorded on
the tracker. For a tool the LLM called, that is after every tool call in the
same LLM response has run; for an ordered-block ``execute_tool`` step, it is
after the step has advanced. If another tool in the same response paused for
confirmation, the instructions wait until the user has answered. Confirming
runs the paused tool and then its instructions, and also releases instructions
from tools that already ran. Declining never runs the paused tool, so its
instructions are never produced; instructions from tools that already ran
still apply. When ``utter_on_user_denial`` ends the turn, the new skill is
already on the stack and its steps run on the next user turn. An instruction
that cannot be applied is logged and skipped without failing the turn.

Only LLM-dispatched tools and ``execute_tool`` steps honour ``next``.
Correction replay, memory validation tools (``run_after_setting_<field>``),
button-source tools, and settable-field writes ignore it (with a warning log).

To call another tool from a tool, call it as plain Python:
``await other_tool(..., context=context)``.
"""

from __future__ import annotations

from typing import Any, TypeAlias

from pydantic import BaseModel, ConfigDict, Field


class ActivateSkill(BaseModel):
    """Instruction to start a skill once the current tool's result is recorded.

    Constructed by keyword: ``ActivateSkill(skill_id="handoff")`` enters the
    skill's entry target. A skill with prose starts at its instructions. A
    blocks-only skill starts at its one entry block: the ordered block that
    no other block in the skill ``call:``s or ``link:``s. The block id can be
    anything. ``ActivateSkill(skill_id="handoff", ordered_block="agent")``
    enters that ordered block and always starts it from its first step; a
    specific step cannot be targeted.

    The handoff behaves like a ``call:`` step or an ``@skill_id`` reference in
    prose: the current skill waits, the target runs, and when it finishes the
    conversation returns to where it left off. Skills with
    ``llm_invokable: false`` can be targeted, so a skill can be reachable only
    through a tool. ``unavailable: true`` skills and internal blocks
    (``routable: false``) are refused, and a target already on the stack is
    left alone. An unknown skill, an ``ordered_block`` the skill
    does not have, or a refused target is logged and skipped.
    """

    model_config = ConfigDict(frozen=True)

    skill_id: str
    ordered_block: str | None = None


# Widen to a ``Union`` once a second instruction kind exists.
NextInstruction: TypeAlias = ActivateSkill


class ToolResult(BaseModel):
    """Typed return value of a builder tool.

    Attributes:
        llm_response: Structured payload returned to the LLM as the tool's
            result — any JSON-serialisable value. Used for LLM-invoked tools
            and ordered-block ``execute_tool`` steps; ignored for memory
            validation tools.
        next: Ordered control-flow instructions, applied in list order after
            the tool's result is recorded (and, for ``execute_tool`` steps,
            after the step advanced). Honoured only for LLM-dispatched tools
            and ``execute_tool`` steps; correction replay, memory validation
            tools, button-source tools, and settable-field writes ignore it.
            An instruction that cannot be applied is logged and skipped.
    """

    model_config = ConfigDict(frozen=True)

    llm_response: Any = None
    next: list[NextInstruction] = Field(default_factory=list)
