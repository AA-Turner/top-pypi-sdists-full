"""Condition expression types and evaluators for skill primitives.

Conditions in skill YAML are plain expression strings, e.g.::

    "memory.project.authenticated"
    "not memory.card_replace.replacement_reason"
    "memory.transfer_money.amount == 100"
    "memory.skill_a.flag and not memory.skill_b.flag"

The single canonical form is the chained, fully-namespaced
``memory.{namespace}.{entry_name}`` — where ``{namespace}`` is a skill id, the
``project`` scope, or the ``system`` scope.  ``memory.transfer_money.amount``
resolves to the fully-qualified slot name ``"transfer_money.amount"`` in the
memory-values dict produced by
:meth:`~rasa.mantle.memory.manager.MemoryManager.read_all`.

One-level ``memory.entry`` and bare ``entry`` without the ``memory.`` prefix are
**not** supported: every condition must name its scope. The legacy ``session.*``
prefix is rejected.
"""

from __future__ import annotations

import ast
from collections.abc import Mapping, Sequence
from functools import lru_cache
from typing import Any

import structlog
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from rasa.mantle.config.agent_settings import (
    AGENT_SETTINGS_ROOT,
    agent_setting_key,
    readable_agent_setting_paths,
)

structlogger = structlog.get_logger()

# ---------------------------------------------------------------------------
# Type alias
# ---------------------------------------------------------------------------

Condition = str
"""A plain expression string evaluated against memory values at runtime."""


# Author-facing ``tool_constraints`` / ``requires_confirmation`` field names.
REQUIRES_FIELD = "requires"
PRECONDITION_FIELD = "precondition"
REQUIRES_CONFIRMATION_FIELD = "requires_confirmation"
ON_SUCCESS_FIELD = "on_success"
ON_FAILURE_FIELD = "on_failure"
LLM_INVOKABLE_FIELD = "llm_invokable"
ENABLED_FIELD = "enabled"
UTTER_FOR_CONFIRMATION_FIELD = "utter_for_confirmation"
UTTER_ON_USER_DENIAL_FIELD = "utter_on_user_denial"

TOOL_CONSTRAINT_FIELDS: tuple[str, ...] = (
    REQUIRES_FIELD,
    REQUIRES_CONFIRMATION_FIELD,
    ON_SUCCESS_FIELD,
    ON_FAILURE_FIELD,
    LLM_INVOKABLE_FIELD,
)
TOOL_CONSTRAINT_STRING_FIELDS: tuple[str, ...] = (
    REQUIRES_FIELD,
    ON_SUCCESS_FIELD,
    ON_FAILURE_FIELD,
)
REQUIRES_CONFIRMATION_FIELDS: tuple[str, ...] = (
    ENABLED_FIELD,
    UTTER_FOR_CONFIRMATION_FIELD,
    UTTER_ON_USER_DENIAL_FIELD,
)

# Author-facing skill ``utter:`` trigger field names.
UTTER_ON_FIELD = "on"
UTTER_WHEN_FIELD = "when"
UTTER_ON_ACTIVATE_VALUE = "activate"


# ---------------------------------------------------------------------------
# Pydantic types
# ---------------------------------------------------------------------------


class RequiresConfirmation(BaseModel):
    """Confirmation gate settings for a tool under ``tool_constraints``.

    ``enabled`` turns the confirmation pause on (default ``False``). When
    enabled, the gate pauses before the builder tool runs and resumes only via
    ``resolve_tool_confirmation``. ``utter_for_confirmation`` and
    ``utter_on_user_denial`` are optional names of responses in
    ``responses.yml``. When a name is omitted, the LLM handles that response.
    When supplied, train validation requires the name to exist with a non-empty
    body; the confirmation gate resolves and emits it at pause or decline time.
    Placeholders in those response bodies must use scoped
    ``{memory.<skill_id|project|system>.<entry_name>}`` form (train rejects legacy
    ``{session.*}`` and bare ``{entry}``); substitution uses
    :class:`~rasa.mantle.memory.manager.MemoryManager`.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    utter_for_confirmation: str | None = None
    utter_on_user_denial: str | None = None


def is_confirmation_gate_active(
    confirmation: RequiresConfirmation | None,
) -> bool:
    """Return whether a tool should pause for confirmation.

    Frontmatter compilation stores ``None`` when ``enabled`` is false. Target
    ``tools:`` parsing and direct model construction may still carry a
    ``RequiresConfirmation`` with ``enabled=False``; callers must treat that
    the same as unset so irreversible tools are not paused.
    """
    return confirmation is not None and confirmation.enabled


class GatedTool(BaseModel):
    """A tool with optional availability, confirmation, and outcome triggers.

    ``requires`` gates when the tool may run. ``requires_confirmation`` is set
    when confirmation is enabled (``enabled: true``); nested
    ``utter_for_confirmation`` / ``utter_on_user_denial`` are optional
    ``responses.yml`` response names (omitted names leave that response to the
    LLM). ``on_success`` / ``on_failure`` name verbatim responses in
    ``responses.yml``. Response-name fields are parsed and validated at train
    time. Placeholders in those response bodies must use scoped
    ``{memory.<skill_id|project|system>.<entry_name>}`` (train rejects legacy
    ``{session.*}`` and bare ``{entry}``); substitution uses
    :class:`~rasa.mantle.memory.manager.MemoryManager`.
    :class:`~rasa.mantle.orchestration.verbatim_triggers.VerbatimTriggerEvaluator`
    emits outcome fields after the builder tool result. The confirmation gate
    does not read these outcome fields.

    ``llm_invokable`` (default ``True``) says whether the model may call the
    tool. ``False`` withholds it from the LLM and refuses model-emitted calls,
    while ordered-block ``execute_tool`` steps still run it (subject to
    ``requires``). It is orthogonal to ``requires``, the twin of the memory
    ``llm_settable`` flag.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    requires: Condition | None = None
    requires_confirmation: RequiresConfirmation | None = None
    on_success: str | None = None
    on_failure: str | None = None
    llm_invokable: StrictBool = True

    @field_validator("requires_confirmation", mode="before")
    @classmethod
    def _drop_disabled_confirmation(cls, value: Any) -> Any:
        """Treat ``enabled: false`` / empty mapping like an absent gate."""
        if value is None:
            return None
        if isinstance(value, RequiresConfirmation):
            return value if value.enabled else None
        if isinstance(value, Mapping):
            if value.get(ENABLED_FIELD) is not True:
                return None
            return value
        return value


class VerbatimTrigger(BaseModel):
    """A verbatim response trigger from skill frontmatter ``utter:``.

    At least one of ``on_activate`` or ``when_condition`` must be set; both may be
    set on the same entry. ``on_activate`` fires when the owning skill is activated;
    ``when_condition`` is a :data:`Condition` expression evaluated after memory
    writes at runtime, and fires when it first becomes true.
    """

    model_config = ConfigDict(frozen=True)

    response_name: str
    on_activate: bool = False
    when_condition: Condition | None = None


class NextBranch(BaseModel):
    """A conditional branch in a RouteStep.

    ``if_`` is the condition expression; ``None`` means this is the fallback
    (``else``) branch. The first matching branch wins.
    """

    model_config = ConfigDict(frozen=True, populate_by_name=True)

    if_: Condition | None = Field(None, alias="if")
    then: str


# ---------------------------------------------------------------------------
# Expression evaluator
# ---------------------------------------------------------------------------


_MEMORY_ROOT = "memory"
_LEGACY_SESSION_ROOT = "session"
_REFERENCE_FORMS = (
    "Memory must be referenced via the namespaced form "
    "'memory.<skill_id|project|system>.<entry_name>', and agent settings as "
    "'agent.<path>', with the path from agent.yml of a single value (a number, "
    "text, or true/false)."
)


class ConditionEvaluationError(Exception):
    """Raised when a condition expression cannot be parsed or evaluated."""


class _PartialKey(BaseModel):
    """Intermediate result of resolving the first (namespace) segment of a chain.

    Returned for the first attribute after ``memory`` so that a subsequent
    ``visit_Attribute`` call can compose the full slot name ``"{key}.{attr}"``.

    Example — ``memory.transfer_money.amount``:
    1. ``visit_Name("memory")``        → ``_MemoryNamespace``
    2. ``visit_Attribute(.transfer_money)`` → ``_PartialKey(key="transfer_money")``
    3. ``visit_Attribute(.amount)``      → ``_memory_values["transfer_money.amount"]``

    ``__bool__`` is ``False`` so that a not-yet-completed chain (e.g. an
    unqualified ``memory.something`` with no second segment) evaluates as falsy
    rather than raising.
    """

    model_config = ConfigDict(frozen=True)

    key: str

    def __bool__(self) -> bool:
        return False


class _PartialAgentSetting(BaseModel):
    """An ``agent.<path>`` reference that does not name a readable setting yet.

    ``agent.voice`` becomes ``_PartialAgentSetting(path="voice")``; the next
    attribute completes ``agent.voice.max_silence_check_ins``. Falsy, like
    :class:`_PartialKey`.
    """

    model_config = ConfigDict(frozen=True)

    path: str

    def __bool__(self) -> bool:
        return False


class _MemoryNamespace:
    """Provides ``memory.<namespace>.<entry>`` attribute access over memory values.

    The first attribute after ``memory`` always yields a :class:`_PartialKey`;
    the full namespaced slot name is composed on the second attribute access in
    :meth:`_ExpressionEvaluator.visit_Attribute`. There is no one-level
    ``memory.entry`` shortcut — every reference must name its scope.
    """

    def __init__(self, memory_values: dict[str, Any]) -> None:
        self._values = memory_values

    def __getattr__(self, name: str) -> Any:
        return _PartialKey(key=name)


@lru_cache(maxsize=256)
def _parse_expression(expr: str) -> ast.Expression:
    """Parse once: routing evaluates the same few conditions on every turn.

    The evaluator only reads the tree, so sharing a cached one is safe.
    """
    return ast.parse(expr, mode="eval")


class _ExpressionEvaluator(ast.NodeVisitor):
    """AST-based evaluator for safe condition expressions.

    Supports (must stay aligned with :class:`_ConditionSyntaxValidator`):
    - Attribute access:  ``memory.<namespace>.<entry>``
    - Agent settings:    ``agent.<path>`` for a path in
      :func:`~rasa.mantle.config.agent_settings.readable_agent_setting_paths`,
      read from the values under
      :func:`~rasa.mantle.config.agent_settings.agent_setting_key`
    - Comparisons:       ``==``, ``!=``, ``<``, ``<=``, ``>``, ``>=``
    - Boolean ops:       ``and``, ``or``, ``not``
    - Constants:         strings, numbers, booleans, None
    - Parentheses

    Rejects other names, incomplete ``memory`` / ``memory.foo``, legacy ``session.*``,
    calls, lists,
    ``in``, ``+``, and similar. Anything outside this set raises
    :exc:`ConditionEvaluationError`.
    """

    def __init__(self, memory_values: dict[str, Any]) -> None:
        self._memory_values = memory_values
        self._memory = _MemoryNamespace(memory_values)

    def evaluate(self, expr: str) -> bool:
        try:
            tree = _parse_expression(expr)
        except SyntaxError as exc:
            raise ConditionEvaluationError(
                f"Invalid condition expression {expr!r}: {exc}"
            ) from exc
        try:
            result = self.visit(tree.body)
        except TypeError as exc:
            # e.g. ordering ops on incompatible runtime types (str >= int).
            raise ConditionEvaluationError(
                f"Condition expression {expr!r} could not be evaluated: {exc}"
            ) from exc
        return bool(result)

    def visit_Expression(self, node: ast.Expression) -> Any:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> Any:
        return node.value

    def visit_Name(self, node: ast.Name) -> Any:
        if node.id == _LEGACY_SESSION_ROOT:
            raise ConditionEvaluationError(
                "Legacy 'session.*' memory references are not supported. "
                f"{_REFERENCE_FORMS}"
            )
        if node.id == _MEMORY_ROOT:
            return self._memory
        if node.id == AGENT_SETTINGS_ROOT:
            return _PartialAgentSetting(path="")
        raise ConditionEvaluationError(
            f"Unknown name {node.id!r} in condition expression. {_REFERENCE_FORMS}"
        )

    def visit_Attribute(self, node: ast.Attribute) -> Any:
        obj = self.visit(node.value)
        if isinstance(obj, _PartialAgentSetting):
            path = f"{obj.path}.{node.attr}" if obj.path else node.attr
            if path in readable_agent_setting_paths():
                return self._memory_values.get(agent_setting_key(path))
            return _PartialAgentSetting(path=path)
        if isinstance(obj, _MemoryNamespace):
            # First level (memory.<namespace>) — always defer to a _PartialKey
            # so the namespaced slot key is composed on the next attribute.
            return _PartialKey(key=node.attr)
        if isinstance(obj, _PartialKey):
            # Second (or deeper) level: memory.<skill_id>.<entry_name>.
            # Compose the full namespaced slot key and resolve it.
            full_key = f"{obj.key}.{node.attr}"
            return self._memory_values.get(full_key)
        raise ConditionEvaluationError(
            f"Unsupported attribute access on {type(obj).__name__!r} in "
            f"expression. {_REFERENCE_FORMS}"
        )

    def visit_BoolOp(self, node: ast.BoolOp) -> Any:
        if isinstance(node.op, ast.And):
            return all(self.visit(v) for v in node.values)
        if isinstance(node.op, ast.Or):
            return any(self.visit(v) for v in node.values)
        raise ConditionEvaluationError(f"Unsupported boolean operator: {node.op!r}")

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Any:
        if isinstance(node.op, ast.Not):
            return not self.visit(node.operand)
        raise ConditionEvaluationError(f"Unsupported unary operator: {node.op!r}")

    def visit_Compare(self, node: ast.Compare) -> Any:
        left = self.visit(node.left)
        for op, comparator in zip(node.ops, node.comparators):
            right = self.visit(comparator)
            if isinstance(op, ast.Eq):
                result = left == right
            elif isinstance(op, ast.NotEq):
                result = left != right
            elif isinstance(op, ast.Lt):
                result = left < right
            elif isinstance(op, ast.LtE):
                result = left <= right
            elif isinstance(op, ast.Gt):
                result = left > right
            elif isinstance(op, ast.GtE):
                result = left >= right
            else:
                raise ConditionEvaluationError(
                    f"Unsupported comparison operator: {op!r}"
                )
            if not result:
                return False
            left = right
        return True

    def generic_visit(self, node: ast.AST) -> Any:
        raise ConditionEvaluationError(
            f"Unsupported expression node {type(node).__name__!r}. "
            "Conditions support: attribute access, comparisons, boolean operators, "
            "and constants."
        )


def evaluate_expression(expr: str, memory_values: dict[str, Any]) -> bool:
    """Evaluate a condition expression string against the current memory values.

    Args:
        expr: A plain expression string, e.g. ``"memory.project.authenticated"``
            or ``"memory.pay.amount == 100 and not memory.pay.declined"``.
        memory_values: Current memory values keyed by memory key, plus readable
            agent settings keyed by
            :func:`~rasa.mantle.config.agent_settings.agent_setting_key` (see
            :meth:`~rasa.mantle.memory.manager.MemoryManager.condition_values`).

    Returns:
        ``True`` if the expression evaluates to a truthy value, ``False`` otherwise.

    Raises:
        ConditionEvaluationError: If the expression cannot be parsed or contains
            unsupported constructs.
    """
    return _ExpressionEvaluator(memory_values).evaluate(expr)


def validate_condition_syntax(expr: str) -> None:
    """Check that *expr* parses and uses only supported condition constructs.

    Walks the AST without evaluating against memory, so train-time validation
    accepts valid ordering operators (e.g. ``>=``) even when values are unset.
    Memory references must be the canonical two-level form
    ``memory.<namespace>.<entry>``. Agent settings must be ``agent.<path>``
    with a readable path.

    Args:
        expr: A plain condition expression string.

    Raises:
        ConditionEvaluationError: When the expression cannot be parsed or contains
            unsupported constructs.
    """
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ConditionEvaluationError(
            f"Invalid condition expression {expr!r}: {exc}"
        ) from exc
    # Parse only proves valid Python; this enforces engine-specific condition rules.
    _ConditionSyntaxValidator().visit(tree)


class _ConditionSyntaxValidator(ast.NodeVisitor):
    """Reject unsupported AST nodes without evaluating the expression.

    Train-time dry check: same allowlist as :class:`_ExpressionEvaluator`, but
    does not read memory (so unset values do not affect validity).

    Enforces engine-specific condition rules beyond valid Python syntax:

    - Memory only as ``memory.<namespace>.<entry>`` (not bare ``memory`` /
      ``memory.foo``, legacy ``session.*``, or other names)
    - Agent settings only as ``agent.<path>`` with a readable path
    - Boolean ops: ``and`` / ``or`` only
    - Unary: ``not`` only
    - Comparisons: ``==``, ``!=``, ``<``, ``<=``, ``>``, ``>=`` only
    - Constants allowed; anything else (calls, lists, ``in``, ``+``, …) rejected
    """

    def visit_Expression(self, node: ast.Expression) -> None:
        self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> None:
        return

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == _LEGACY_SESSION_ROOT:
            raise ConditionEvaluationError(
                "Legacy 'session.*' memory references are not supported. "
                f"{_REFERENCE_FORMS}"
            )
        # Bare ``memory`` / ``agent`` is incomplete; valid chains are validated
        # as Attribute nodes and do not recurse into this Name.
        if node.id in (_MEMORY_ROOT, AGENT_SETTINGS_ROOT):
            raise ConditionEvaluationError(
                f"Incomplete reference {node.id!r}. {_REFERENCE_FORMS}"
            )
        raise ConditionEvaluationError(
            f"Unknown name {node.id!r} in condition expression. {_REFERENCE_FORMS}"
        )

    def visit_Attribute(self, node: ast.Attribute) -> None:
        # Check the whole chain here and do not visit its parts: otherwise a
        # short ``memory.foo`` would pass as the start of a valid chain.
        if _memory_key_from_dsl_attribute(node) is not None:
            return
        if _agent_setting_path_from_attribute(node) in readable_agent_setting_paths():
            return
        raise ConditionEvaluationError(
            f"Invalid reference {ast.unparse(node)!r} in condition. {_REFERENCE_FORMS}"
        )

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        if not isinstance(node.op, (ast.And, ast.Or)):
            raise ConditionEvaluationError(f"Unsupported boolean operator: {node.op!r}")
        for value in node.values:
            self.visit(value)

    def visit_UnaryOp(self, node: ast.UnaryOp) -> None:
        if not isinstance(node.op, ast.Not):
            raise ConditionEvaluationError(f"Unsupported unary operator: {node.op!r}")
        self.visit(node.operand)

    def visit_Compare(self, node: ast.Compare) -> None:
        for op in node.ops:
            if not isinstance(
                op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
            ):
                raise ConditionEvaluationError(
                    f"Unsupported comparison operator: {op!r}"
                )
        self.visit(node.left)
        for comparator in node.comparators:
            self.visit(comparator)

    def generic_visit(self, node: ast.AST) -> None:
        raise ConditionEvaluationError(
            f"Unsupported expression node {type(node).__name__!r}. "
            "Conditions support: attribute access, comparisons, boolean operators, "
            "and constants."
        )


def extract_memory_keys(expr: str) -> frozenset[str]:
    """Return fully-qualified memory keys referenced via ``memory.*`` in *expr*.

    Only the canonical two-level form ``memory.<namespace>.<entry>`` is
    recognised (matching :class:`_ExpressionEvaluator`).

    Args:
        expr: A plain condition expression string.

    Returns:
        Memory keys such as ``card_replace.replacement_reason`` or
        ``project.authenticated``.

    Raises:
        ConditionEvaluationError: When *expr* cannot be parsed.
    """
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ConditionEvaluationError(
            f"Invalid condition expression {expr!r}: {exc}"
        ) from exc
    # Needed so train validation can reject if: refs to unreadable /
    # other-skill memory (syntax-OK alone is not enough).
    return _MemoryKeyExtractor().visit(tree)


class _MemoryKeyExtractor(ast.NodeVisitor):
    """Collect ``memory.<namespace>.<entry>`` keys from a condition AST."""

    def __init__(self) -> None:
        self._keys: set[str] = set()

    def visit(self, node: ast.AST) -> frozenset[str]:
        super().visit(node)
        return frozenset(self._keys)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        key = _memory_key_from_dsl_attribute(node)
        if key is not None:
            self._keys.add(key)
        self.generic_visit(node)


def _agent_setting_path_from_attribute(node: ast.Attribute) -> str | None:
    """Return the path of an ``agent.<path>`` attribute node, else ``None``.

    ``agent.voice.max_silence_check_ins`` gives ``voice.max_silence_check_ins``.
    The path is returned whether or not it is readable; callers check that.
    """
    segments = [node.attr]
    value = node.value
    while isinstance(value, ast.Attribute):
        segments.append(value.attr)
        value = value.value
    if not isinstance(value, ast.Name) or value.id != AGENT_SETTINGS_ROOT:
        return None
    return ".".join(reversed(segments))


def _memory_key_from_dsl_attribute(node: ast.Attribute) -> str | None:
    """Return the memory key for a ``memory.<namespace>.<entry>`` attribute node.

    Shared helper for :class:`_ConditionSyntaxValidator` and
    :class:`_MemoryKeyExtractor`.

    Returns ``namespace.entry`` when *node* is ``memory.<namespace>.<entry>``,
    else ``None``. One place defines the canonical memory-reference shape so
    syntax checks and key extraction cannot drift apart.
    """
    if not isinstance(node.value, ast.Attribute):
        return None
    namespace_node = node.value
    if not isinstance(namespace_node.value, ast.Name):
        return None
    if namespace_node.value.id != _MEMORY_ROOT:
        return None
    return f"{namespace_node.attr}.{node.attr}"


def _try_parse_memory_reference(expr: str) -> str | None:
    """Return the memory key for a canonical memory DSL reference, or ``None``.

    Only two-level references (``memory.<namespace>.<entry>``) count. Literals,
    expressions with operators, and invalid syntax return ``None`` so callers
    treat them as non-references (e.g. pass parameter values through unchanged).
    """
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        # Expected for non-reference strings; do not log — this is the
        # "not a memory reference" path, not an authoring error.
        return None
    body = tree.body
    if isinstance(body, ast.Attribute):
        return _memory_key_from_dsl_attribute(body)
    return None


def is_memory_reference_value(value: object) -> bool:
    """Return whether an execute-step parameter value is a memory reference."""
    return isinstance(value, str) and _try_parse_memory_reference(value) is not None


def resolve_parameter_map(
    parameters: dict[str, Any], memory_values: dict[str, Any]
) -> dict[str, Any]:
    """Resolve ``memory.*`` references in a parameter map to memory values.

    Each value that is a canonical ``memory.<namespace>.<entry>`` reference is
    replaced with its current memory value (``None`` when unset); all other
    values (literal strings, numbers, booleans) are passed through unchanged.
    """
    resolved: dict[str, Any] = {}
    for name, value in parameters.items():
        if isinstance(value, str):
            key = _try_parse_memory_reference(value)
            if key is not None:
                resolved[name] = memory_values.get(key)
                continue
        resolved[name] = value
    return resolved


def mismatched_argument_names(
    *,
    tool_args: Mapping[str, Any],
    memory_values: Mapping[str, Any],
    ordered_step_parameter_maps: Sequence[Mapping[str, Any]],
    active_skill_id: str,
) -> list[str]:
    """Return every model argument that disagrees with a stored skill value.

    A stored field is the same fact as an argument only when its name equals
    the argument. A longer or shorter name is a different field:
    ``selected_card_id`` does not constrain ``card_id``. Parameter maps passed
    in are the active skill's ordered steps, whichever tool they run. An
    argument bound there to a ``memory.<active skill>.<entry>`` value is the
    same fact on every tool of the skill that takes it.

    ``None`` and list or dict values are not compared. Text is stripped and
    compared case-insensitively, and ``str`` of both sides is used so ``1001``
    and ``"1001"`` agree. An empty skill id allows the call.

    Args:
        tool_args: Arguments the model chose for this call.
        memory_values: Current memory keyed by ``namespace.entry``.
        ordered_step_parameter_maps: Skill ordered-step ``parameters`` maps.
        active_skill_id: Skill whose stored values may constrain the call.

    Returns:
        Each disagreeing argument name, in ``tool_args`` order. An empty list
        means the call is allowed.
    """
    if not active_skill_id:
        return []
    prefix = f"{active_skill_id}."
    return [
        argument_name
        for argument_name, argument_value in tool_args.items()
        if _argument_disagrees(
            argument_name,
            argument_value,
            memory_values,
            ordered_step_parameter_maps,
            prefix,
        )
    ]


def _argument_disagrees(
    argument_name: str,
    argument_value: Any,
    memory_values: Mapping[str, Any],
    ordered_step_parameter_maps: Sequence[Mapping[str, Any]],
    prefix: str,
) -> bool:
    """Return whether one model argument disagrees with any linked stored value.

    Args:
        argument_name: Model argument being checked.
        argument_value: The value the model passed for that argument.
        memory_values: Current memory keyed by ``namespace.entry``.
        ordered_step_parameter_maps: Skill ordered-step ``parameters`` maps.
        prefix: ``<active skill id>.`` used to scope keys to the active skill.

    Returns:
        ``True`` when a set, scalar stored value differs from the argument.
    """
    argument_text = _comparison_text(argument_value)
    for key in _linked_memory_keys(argument_name, ordered_step_parameter_maps, prefix):
        stored = memory_values.get(key)
        if stored is None or isinstance(stored, (list, dict)):
            continue
        if _comparison_text(stored) != argument_text:
            return True
    return False


def _linked_memory_keys(
    argument_name: str,
    ordered_step_parameter_maps: Sequence[Mapping[str, Any]],
    prefix: str,
) -> list[str]:
    """Return the active-skill memory keys that must agree with one argument.

    Args:
        argument_name: Model argument being checked.
        ordered_step_parameter_maps: Skill ordered-step ``parameters`` maps.
        prefix: ``<active skill id>.`` used to scope keys to the active skill.

    Returns:
        Memory keys whose values, when set, must equal the argument.
    """
    keys = [f"{prefix}{argument_name}"]
    for parameters in ordered_step_parameter_maps:
        raw_value = parameters.get(argument_name)
        if not isinstance(raw_value, str):
            continue
        referenced_key = _try_parse_memory_reference(raw_value)
        if referenced_key is not None and referenced_key.startswith(prefix):
            keys.append(referenced_key)
    return list(dict.fromkeys(keys))


def _comparison_text(value: Any) -> str:
    """Return the text used to compare a stored value with a model argument.

    Text ignores surrounding spaces and letter case. Other scalars keep the
    casing of ``str`` so ``False`` and ``"false"`` stay distinct.

    Args:
        value: A stored memory value or a model argument.

    Returns:
        The comparison text.
    """
    if isinstance(value, str):
        return value.strip().casefold()
    return str(value).strip()


# ---------------------------------------------------------------------------
# NextBranch helpers
# ---------------------------------------------------------------------------


def parse_next_branches(raw_list: list[dict[str, Any]]) -> list[NextBranch]:
    """Parse a list of raw YAML branch dicts into ``NextBranch`` objects.

    Handles both ``if``/``then`` form and the ``else`` shorthand::

        - if: "memory.x == 'foo'"
          then: target_a
        - else: target_b   # fallback; if_ will be None
    """
    branches: list[NextBranch] = []
    for raw in raw_list:
        if "else" in raw:
            branches.append(
                NextBranch.model_validate({"if": None, "then": raw["else"]})
            )
        else:
            branches.append(NextBranch.model_validate(raw))
    return branches


def resolve_next(
    branches: list[NextBranch],
    memory_values: dict[str, Any],
    *,
    skill_id: str | None = None,
    step_id: str | None = None,
    target_id: str | None = None,
) -> str | None:
    """Return the first matching branch's target target/step ID.

      Branches are evaluated in order. A branch with ``if_=None`` (else) matches
      unconditionally and is typically placed last. Returns ``None`` if no branch
      matches (i.e. no else branch and no condition was met).

    Deploy contract: archives must be retrained so ``next:`` / ``complete_when``
    use ``memory.*`` (``rasa train`` rejects ``session.*``). At runtime, branches
    that raise :class:`ConditionEvaluationError` are skipped (fail-closed routing
    toward ``else`` or no match) and logged at error with skill/step context.
    """
    for branch in branches:
        if branch.if_ is None:
            return branch.then
        try:
            if evaluate_expression(branch.if_, memory_values):
                return branch.then
        except ConditionEvaluationError as exc:
            structlogger.error(
                "mantle.conditions.resolve_next.evaluation_failed",
                skill_id=skill_id,
                step_id=step_id,
                target_id=target_id,
                condition=branch.if_,
                error=str(exc),
            )
            continue
    return None
