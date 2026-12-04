"""A model file's header: how it is read, what it must declare, and the
error when it does not.

``header_values`` is the SDK's one reader of the header, which
``ModelFileRewriter.get_variables`` stores; the refusals below re-read the
same lines through it. This module says which values a file's framework and
category need, and words each refusal so it names the broken rule, the line
and the fix instead of letting a bad value fail later inside training. Stdlib
and ``tracebloc.utils.constants`` only, like the rewriter that imports it.
"""

import ast
import difflib
import os
import re
from collections.abc import Iterable, Iterator, Sequence
from enum import Enum
from typing import Any

from tracebloc.utils.constants import (
    CAUSAL_LANGUAGE_MODELING,
    EMBEDDINGS,
    IMAGE_CLASSIFICATION,
    KEYPOINT_DETECTION,
    MASKED_LANGUAGE_MODELING,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    OBJECT_DETECTION,
    PYTORCH_FRAMEWORK,
    SEMANTIC_SEGMENTATION,
    SENTENCE_PAIR_CLASSIFICATION,
    SEQ2SEQ,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    TIME_SERIES_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_TO_EVENT_PREDICTION,
    TOKEN_CLASSIFICATION,
)

#: Refused by ``ModelFileRewriter.prepare_file`` with its retirement note, so
#: the unknown-framework error leaves it alone.
RETIRED_FRAMEWORK = "tensorflow"

#: Self-supervised NLP categories, with the label their messages use.
SELF_SUPERVISED_NLP = {
    MASKED_LANGUAGE_MODELING: "MLM",
    CAUSAL_LANGUAGE_MODELING: "Causal-LM",
    SEQ2SEQ: "Seq2seq",
    EMBEDDINGS: "Embeddings",
}

#: The categories that read each shape value. A category requires the values
#: it reads, and the rewriter drops the ones it does not.
SHAPE_VALUES = {
    "image_size": (
        IMAGE_CLASSIFICATION,
        OBJECT_DETECTION,
        KEYPOINT_DETECTION,
        SEMANTIC_SEGMENTATION,
    ),
    "num_feature_points": (
        TABULAR_CLASSIFICATION,
        TABULAR_REGRESSION,
        TIME_TO_EVENT_PREDICTION,
        KEYPOINT_DETECTION,
        TIME_SERIES_FORECASTING,
        TIME_SERIES_CLASSIFICATION,
    ),
    "sequence_length": (
        TEXT_CLASSIFICATION,
        TOKEN_CLASSIFICATION,
        SENTENCE_PAIR_CLASSIFICATION,
        MULTI_LABEL_TEXT_CLASSIFICATION,
        TEXT_REGRESSION,
        *SELF_SUPERVISED_NLP,
        TIME_SERIES_FORECASTING,
        TIME_SERIES_CLASSIFICATION,
    ),
    "forecast_horizon": (TIME_SERIES_FORECASTING,),
}

#: Categories that predict no class, so declare no ``output_classes``.
NO_OUTPUT_CLASSES = (
    TABULAR_REGRESSION,
    TIME_SERIES_FORECASTING,
    TIME_TO_EVENT_PREDICTION,
    *SELF_SUPERVISED_NLP,
)

#: Categories whose head has one output, the predicted number, whatever the
#: dataset's labels: their ``output_classes`` is 1.
SINGLE_OUTPUT = (TEXT_REGRESSION,)

#: Per required value: the refusal when it is missing, what to declare, and an
#: example line.
_MISSING = {
    "output_classes": (
        "Output classes parameter missing from file",
        "Declare the dataset's number of classes",
        "output_classes = 10",
    ),
    "image_size": (
        "Image size parameter missing from file",
        "Declare the input's side length in pixels",
        "image_size = 224",
    ),
    "num_feature_points": (
        "Number of feature points missing from file",
        "Declare it as a whole number",
        "num_feature_points = 12",
    ),
    "sequence_length": (
        "Sequence length parameter missing from file",
        "Declare it as a whole number",
        "sequence_length = 128",
    ),
    "forecast_horizon": (
        "Forecast horizon parameter missing from file",
        "Declare it as a whole number",
        "forecast_horizon = 1",
    ),
    "vocab_size": (
        "vocab_size parameter missing from file",
        "Self-supervised text models declare their vocabulary size",
        "vocab_size = 30522",
    ),
    "batch_size": (
        "batch_size missing from file",
        "PyTorch models declare their training batch size",
        "batch_size = 16",
    ),
    "max_batch_size": (
        "max_batch_size missing from file",
        "Declare the largest batch the model may be raised to",
        "max_batch_size = 256",
    ),
}

#: Each header value mapped to the characters its value may start with: a
#: digit or a quote for the four counts, also a letter, ``_`` or ``-`` otherwise.
_DIGIT_OR_QUOTE = frozenset("0123456789'\"")
_NAME_OR_NUMBER = _DIGIT_OR_QUOTE | frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_-"
)
HEADER_VALUE_START = {
    "framework": _NAME_OR_NUMBER,
    "model_type": _NAME_OR_NUMBER,
    "output_classes": _NAME_OR_NUMBER,
    "main_method": _NAME_OR_NUMBER,
    "main_class": _NAME_OR_NUMBER,
    "image_size": _NAME_OR_NUMBER,
    "batch_size": _NAME_OR_NUMBER,
    "max_batch_size": _NAME_OR_NUMBER,
    "category": _NAME_OR_NUMBER,
    "model_id": _NAME_OR_NUMBER,
    "num_feature_points": _DIGIT_OR_QUOTE,
    "sequence_length": _DIGIT_OR_QUOTE,
    "forecast_horizon": _DIGIT_OR_QUOTE,
    "hf_token": _NAME_OR_NUMBER,
    "tokenizer_id": _NAME_OR_NUMBER,
    "vocab_size": _DIGIT_OR_QUOTE,
}

#: Any line assigning a name: its indent, the name, a type annotation and the
#: value. Every reader in this module filters these matches.
_ASSIGNMENT = re.compile(
    r"^(?P<indent>[ \t]*)(?P<name>\w+)\s*(?P<annotation>:[^=]*)?=(?!=)\s*(?P<rhs>.*)$"
)
_UNPARSED = object()
_WHOLE_NUMBER = re.compile(r"[0-9]+")
_QUOTED = re.compile(r"""(["'])[^"']+\1""")
_FRAMEWORK_EXAMPLE = 'framework = "pytorch"'
_LINE_SHOWN = 60


def header_values(lines: Iterable[str]) -> Iterator[tuple[str, Any]]:
    """Each ``(name, value)`` the header in ``lines`` declares, in file order.

    A header line is unindented and unannotated, assigns a name in
    ``HEADER_VALUE_START``, and its value starts with one of that name's
    characters; the value is parsed by ``parse_value``. A name declared twice
    is yielded twice, so a reader that keeps the last one gets the last line.
    """
    for _, _, match in _assignments(lines):
        name, rhs = match.group("name"), match.group("rhs")
        if (
            not match.group("indent")
            and match.group("annotation") is None
            and rhs[:1] in HEADER_VALUE_START.get(name, ())
        ):
            yield name, parse_value(rhs.strip())


def parse_value(raw: str) -> Any:
    """The Python value of a header line's right-hand side ``raw``.

    ``ast.literal_eval`` gives ints, floats, bools and quoted strings their
    type, and reads a quoted string before any comment is stripped, so a ``#``
    inside it (``tag = 'rev#42'``) stays (#750). Otherwise a trailing
    ``# comment`` is dropped and the rest is tried again, then taken as text
    with its quotes removed (``main_class = MyModel``). An empty string is
    ``None``, which the missing-value checks test for.
    """
    parsed = _try_literal_eval(raw)
    if parsed is _UNPARSED:
        head = raw.split("#", 1)[0].strip()
        if head and head != raw:
            parsed = _try_literal_eval(head)
        if parsed is _UNPARSED:
            parsed = head.replace("'", "").replace('"', "")
    if parsed == "":
        return None
    return parsed


def _try_literal_eval(raw: str) -> Any:
    try:
        return ast.literal_eval(raw)
    except (ValueError, SyntaxError):
        return _UNPARSED


def check_category(category: object, expected: object) -> None:
    """Raise when the model's declared ``category`` is not the dataset's.

    Runs before ``required_values``, so a model for another task is refused for
    that and not for a header value only its own category would need. No
    ``expected`` (an upload without a dataset): nothing to compare.
    """
    if expected and category != expected:
        raise Exception(
            f"This model is for {category}, but the dataset is {expected}. "
            f"Upload a model whose category is {expected}."
        )


def check_choice(name: str, value: object, choices: Iterable[Enum]) -> None:
    """Raise unless ``value`` is one of ``choices``' values, naming the closest.

    ``choices`` is a ``str`` enum such as ``Framework`` or ``TaskCategory``.
    """
    allowed: list[str] = [choice.value for choice in choices]
    if value in allowed:
        return
    text = str(value)
    close = difflib.get_close_matches(text.lower(), allowed, n=1)
    hint = f" Did you mean {close[0]!r}?" if close else ""
    raise Exception(
        f"{name} {text!r} is not a known {name}.{hint} "
        f"Valid values: {', '.join(allowed)}."
    )


def required_values(framework: str, category: str) -> list[str]:
    """The int values a ``framework`` model of ``category`` must declare, in
    the order they are checked."""
    names = [] if category in NO_OUTPUT_CLASSES else ["output_classes"]
    names += [name for name, used_by in SHAPE_VALUES.items() if category in used_by]
    if category in SELF_SUPERVISED_NLP:
        names.append("vocab_size")
    if framework == PYTORCH_FRAMEWORK:
        names.append("batch_size")
    return names


def whole_number(
    name: str, value: object, lines: Sequence[str], minimum: int | None = None
) -> int:
    """``value`` as the int that header value ``name`` must be.

    ``value`` is what the rewriter read for ``name`` (``None`` when no line
    matched) and ``lines`` is the file's text. A quoted whole number counts, as
    in the backend's reader: ``"16"`` is 16. Anything else, or a number below
    ``minimum`` when one is given, raises, naming the file's line for ``name``
    when there is one.
    """
    number = None
    if isinstance(value, int) and not isinstance(value, bool):
        number = value
    elif isinstance(value, str) and _WHOLE_NUMBER.fullmatch(value):
        number = int(value)
    missing, what, example = _MISSING[name]
    if number is not None:
        if minimum is None or number >= minimum:
            return number
        found = _last_assignment(lines, name, indented=False)
        where = f"line {found.number}: `{found.shown}`" if found else f"{name} is {number}"
        raise Exception(
            f"{where} is not a whole number of at least {minimum}. "
            f"Write the number itself, e.g. `{example}`."
        )
    found = _last_assignment(lines, name, indented=False)
    if found is None or (found.plain and not _value_text(found.rhs)):
        if value in (None, ""):
            raise Exception(f"{missing}. {what}, e.g. `{example}`.")
        raise Exception(
            f"{name} is {value!r}, not a whole number. "
            f"Write the number itself, e.g. `{example}`."
        )
    if found.plain:
        raise Exception(
            f"line {found.number}: `{found.shown}` is not a whole number. "
            f"Write the number itself, e.g. `{example}`."
        )
    text = _value_text(found.rhs)
    fix = f"{name} = {text}" if _WHOLE_NUMBER.fullmatch(text) else example
    raise Exception(f"line {found.number}: `{found.shown}` {found.why}. Write `{fix}`.")


def missing_framework_message(paths: Sequence[str]) -> str:
    """The refusal for an upload in which no ``.py`` file in ``paths`` has the
    unindented ``framework = "..."`` line the rewriter reads."""
    for path in paths:
        with open(path, "r", encoding="utf-8-sig") as source:
            found = _last_assignment(source.read().split("\n"), "framework", indented=True)
        if found is not None:
            where = f" of {os.path.basename(path)}" if len(paths) > 1 else ""
            value = _value_text(found.rhs)
            fix = f"framework = {value}" if _QUOTED.fullmatch(value) else _FRAMEWORK_EXAMPLE
            return (
                f"line {found.number}{where}: `{found.shown}` "
                f"{found.why or 'is not read'}. Write `{fix}`, unindented."
            )
    names = ", ".join(os.path.basename(path) for path in paths) or "the upload"
    return (
        f'No unindented `framework = "..."` line in {names}. Add one, e.g. '
        f"`{_FRAMEWORK_EXAMPLE}`; a `framework: str = ...` line is not read."
    )


class _Assignment:
    """One line that assigns a header name; ``why`` says why the rewriter
    does not read it, and is ``None`` for a plain ``name = value`` line."""

    def __init__(self, number: int, line: str, match: re.Match[str], name: str) -> None:
        self.number = number
        self.shown = _clip(line.strip())
        self.rhs = match.group("rhs")
        self.exact_case = match.group("name") == name
        self.why: str | None
        if not self.exact_case:
            self.why = f"is not read: the name is `{name}`, in lower case"
        elif match.group("indent"):
            self.why = "is not read because it is indented"
        elif match.group("annotation"):
            self.why = "is not read because of the type annotation"
        else:
            self.why = None
        self.plain = self.why is None


def _last_assignment(lines: Iterable[str], name: str, *, indented: bool) -> _Assignment | None:
    """The last line assigning ``name``, in any case, annotated or not, and
    indented only when ``indented``; a line spelling ``name`` exactly wins."""
    found = [
        _Assignment(number, line, match, name)
        for number, line, match in _assignments(lines)
        if match.group("name").casefold() == name
        and (indented or not match.group("indent"))
    ]
    exact = [line for line in found if line.exact_case]
    return (exact or found or [None])[-1]


def _assignments(lines: Iterable[str]) -> Iterator[tuple[int, str, re.Match[str]]]:
    """``(number, line, match)`` for each line of ``lines`` that assigns a
    name, numbered from 1."""
    for number, line in enumerate(lines, start=1):
        match = _ASSIGNMENT.match(line)
        if match:
            yield number, line, match


def _value_text(rhs: str) -> str:
    """The right-hand side without a trailing comment; ``""`` for a value that
    declares nothing (empty quotes or ``None``)."""
    text = rhs.split("#", 1)[0].strip()
    return "" if text in ('""', "''", "None") else text


def _clip(text: str) -> str:
    if len(text) <= _LINE_SHOWN:
        return text
    return text[: _LINE_SHOWN - 3] + "..."
