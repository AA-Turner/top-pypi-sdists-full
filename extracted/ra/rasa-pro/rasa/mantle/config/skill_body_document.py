"""File-shaped model of the ``skill.md`` body for the authoring schema.

The body is the markdown after the frontmatter. These models describe it as a
list of prose paragraphs and ordered block sections, and the JSON Schema
generator exports them as ``skill-md-body``.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from rasa.mantle.config.authoring_documents import OrderedBlockDocument
from rasa.mantle.prompts.memory_prose import collect_incomplete_prose_memory_tokens
from rasa.mantle.skills.conditions import (
    ConditionEvaluationError,
    validate_condition_syntax,
)
from rasa.mantle.skills.prose_at_tokens import (
    COMPLETE_PROSE_BLOCK_REF_PATTERN,
    collect_incomplete_prose_at_tokens,
    incomplete_at_reference_pattern,
)

_INCOMPLETE_AT_REFERENCE_PATTERN = "|".join(
    (
        incomplete_at_reference_pattern("skill", 1),
        incomplete_at_reference_pattern("block", 1),
        incomplete_at_reference_pattern("tool", 1),
        incomplete_at_reference_pattern("memory", 2, flag_glued_bare_prefix=True),
    )
)
"""One regex source (Python ``re`` and JavaScript) for an incomplete ``@`` token.

``@skill``, ``@block``, and ``@tool`` take one id after the prefix. ``@memory``
takes a namespace and a field.
"""

_ORDERED_BLOCK_OPENER = ":::ordered_block"
"""The compiler finds a block by this literal anywhere in the text."""

_FORBIDDEN_TEXT_PATTERN = (
    f"(?:{_INCOMPLETE_AT_REFERENCE_PATTERN})|{_ORDERED_BLOCK_OPENER}"
)
"""What the JSON Schema rejects in ``text``; the model checks the same things."""

_LEGACY_SESSION_CONDITION_PATTERN = r"session\."
"""Reject legacy ``session.*`` in prose ``if``; runtime uses ``memory.*``."""

_BLANK_LINE = re.compile(r"\n[^\S\n]*\n")
_PROSE_BRANCH_MARKERS = ("if:", "else:", "elif:")
_BLOCK_ID_PATTERN = r"^[\w-]+$"

_PROSE_TEXT_DESCRIPTION = (
    "One paragraph of instructions, with no blank line inside. A paragraph that "
    "needs a condition sets `if` instead of starting with an `if:` line. `else:` "
    "and `elif:` do not exist in prose; write another paragraph with its own "
    "`if`. References use one of four forms: `@skill.<skill_id>` starts another "
    "skill and returns, `@block.<block_id>` enters an ordered block of this "
    "skill, `@tool.<name>` names a tool, and `@memory.<namespace>.<field>` "
    "inserts a live memory value. `@skill`, `@block`, and `@tool` take exactly "
    "one id after the prefix. `@memory` takes a namespace and a field. Any other shape "
    "fails `rasa train`. This schema matches ids and reference tokens as ASCII "
    "only, so it rejects non-ASCII ids that `rasa train` accepts. Text cannot "
    "contain `:::ordered_block`; use an `ordered_block` item instead."
)


class ProseParagraphDocument(BaseModel):
    """One prose paragraph in a ``skill.md`` body, with an optional ``if``.

    ``if`` is the condition from the ``if:`` line above a paragraph in
    ``skill.md``. Without it the paragraph is always shown. With it, the
    paragraph is shown while the condition holds.
    """

    model_config = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True, title="prose paragraph"
    )

    type: Literal["prose"]
    text: str = Field(
        min_length=1,
        pattern=r"\S",
        description=_PROSE_TEXT_DESCRIPTION,
        json_schema_extra={"not": {"pattern": _FORBIDDEN_TEXT_PATTERN}},
    )
    if_: str | None = Field(
        default=None,
        alias="if",
        min_length=1,
        pattern=r"^[^\r\n]*\S[^\r\n]*$",
        description=(
            "Condition that shows this paragraph. It is one line in the "
            "condition grammar: memory as `memory.<namespace>.<entry>`, "
            "comparisons `==` `!=` `<` `<=` `>` `>=`, and `and` `or` `not`. "
            "The same grammar as `requires:` and `next:` branches."
        ),
        json_schema_extra={"not": {"pattern": _LEGACY_SESSION_CONDITION_PATTERN}},
    )

    @field_validator("text")
    @classmethod
    def _text_is_one_plain_paragraph(cls, value: str) -> str:
        """Reject text that would split, re-parse, or hold a broken ``@`` token."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("text must not be blank")
        if _BLANK_LINE.search(stripped):
            raise ValueError(
                "text must be one paragraph; a blank line starts a new paragraph"
            )
        first_line = stripped.splitlines()[0].strip()
        if first_line.startswith(_PROSE_BRANCH_MARKERS):
            raise ValueError(
                "text must not start with 'if:', 'else:', or 'elif:'; set 'if' "
                "for a condition, and write another paragraph instead of 'else:'"
            )
        if _ORDERED_BLOCK_OPENER in stripped:
            raise ValueError(
                f"text must not contain {_ORDERED_BLOCK_OPENER!r}; "
                "use an ordered_block item instead"
            )
        incomplete = [
            *collect_incomplete_prose_at_tokens(stripped),
            *collect_incomplete_prose_memory_tokens(stripped),
        ]
        if incomplete:
            raise ValueError(
                f"incomplete @ reference {incomplete[0]!r}; use "
                "'@skill.<id>', '@block.<id>', '@tool.<name>', or "
                "'@memory.<namespace>.<field>'"
            )
        return value

    @field_validator("if_")
    @classmethod
    def _if_is_a_condition(cls, value: str | None) -> str | None:
        """Reject an ``if`` the condition parser does not accept."""
        if value is None:
            return None
        try:
            validate_condition_syntax(value.strip())
        except ConditionEvaluationError as exc:
            raise ValueError(str(exc)) from exc
        return value


class OrderedBlockSectionDocument(OrderedBlockDocument):
    """A ``:::ordered_block id=<id>`` section in a ``skill.md`` body.

    ``id`` is the block id from the fence line. The rest is the block body
    that :class:`OrderedBlockDocument` describes.
    """

    model_config = ConfigDict(
        extra="forbid", frozen=True, title="ordered block section"
    )

    type: Literal["ordered_block"]
    id: str = Field(
        pattern=_BLOCK_ID_PATTERN,
        description=(
            "Block id from `:::ordered_block id=<id>`. `@block.<id>` in prose "
            "enters the block. Unique within the skill. ASCII letters, digits, "
            "`_`, and `-` only in this schema; `rasa train` also accepts "
            "non-ASCII letters."
        ),
    )


SkillBodyItemDocument = Annotated[
    Union[ProseParagraphDocument, OrderedBlockSectionDocument],
    Field(discriminator="type"),
]


class SkillBodyDocument(BaseModel):
    """Authoring shape of the ``skill.md`` body: the markdown after the frontmatter.

    The body is a list in document order. A prose item is one paragraph, with
    an optional ``if`` condition. An ordered block item is a
    ``:::ordered_block`` section. A body needs at least one item.

    ``@block.<id>`` in prose has to name an ordered block in the same body.
    ``@skill``, ``@tool``, and ``@memory`` references are checked against the
    project when it trains, not here.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, title="skill.md body")

    body: list[SkillBodyItemDocument] = Field(min_length=1)

    @model_validator(mode="after")
    def _block_ids_are_unique_and_referenced_blocks_exist(self) -> SkillBodyDocument:
        """Reject duplicate block ids and ``@block`` tokens with no block."""
        block_ids: list[str] = [
            item.id
            for item in self.body
            if isinstance(item, OrderedBlockSectionDocument)
        ]
        duplicates = sorted({id_ for id_ in block_ids if block_ids.count(id_) > 1})
        if duplicates:
            raise ValueError(f"duplicate ordered block id {duplicates[0]!r}")
        known = set(block_ids)
        for item in self.body:
            if not isinstance(item, ProseParagraphDocument):
                continue
            for match in COMPLETE_PROSE_BLOCK_REF_PATTERN.finditer(item.text):
                if match.group(1) not in known:
                    raise ValueError(
                        f"unknown ordered block {match.group(1)!r}; "
                        "@block.<id> must name a block defined in this body"
                    )
        return self
