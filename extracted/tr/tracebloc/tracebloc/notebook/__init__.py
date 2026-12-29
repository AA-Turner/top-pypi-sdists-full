"""Render the Run tab's training-plan cell from the family templates.

One template per **family** (six), with conditional cells that cover the
twenty legal ``(category, framework)`` pairs. The templates ship in this
package (``templates/*.tpl``) rather than in ``start-training``, so the
SDK version the notebook image pins is also the template version.

What it returns
---------------
:func:`render` returns the **plan cell** as one Python source string: the
family's settings block, plus every fragment whose condition holds, in
document order, ending with ``training.get_training_plan()``. It expects a
``training`` object from ``user.link_model_dataset(...)`` and never calls
``start()``. That is the cell the Run tab shows and runs before Start.

:func:`render_cells` returns the whole rendered notebook as a list of
``{"name", "cell_type", "source"}`` dicts: title, dataset facts, connect,
model, ``tokenizer`` (NLP families only), link, ``plan`` and start. It is what
*Download .ipynb* needs, and where the non-plan conditional cells live.

The kernel call::

    from tracebloc import notebook
    print(notebook.render("image_classification", "pytorch"))

Passing the context in safely
-----------------------------
The context carries text other users wrote (a use-case title, an experiment
name), so the caller must **never splice a context value into kernel
source**. Pass it as data instead. The contract is the environment variable
:data:`CONTEXT_ENV_VAR`, ``TRACEBLOC_RENDER_CONTEXT``: a JSON object, read
whenever ``context`` is ``None``. Set it on the kernel (or write the same
JSON to a file and ``json.load`` it) and the source above is all the caller
sends -- a fixed string with no user text in it. A blank or unset variable is
an empty context; anything but a JSON object raises
:class:`~tracebloc.exceptions.NotebookContextError`. An explicit ``context``,
``{}`` included, wins and the variable is not read.

**The variable is fixed when the pod starts.** It is part of the kernel's
environment, so nothing the user changes in the Run tab afterwards (the
experiment name, the template pick, the validation split, ...) can reach it.
It only covers context known at pod start, and "the env var means no user
text in kernel source" does **not** hold for every render. For a value that
changes after start, the caller must pass ``context=`` explicitly, in one of
three ways: the inline form below, a context file it rewrites before each
render (the kernel source, ``context=json.load(open(path))``, stays fixed), or
a Jupyter comm.

For the inline form (JavaScript caller; the kernel source also needs
``import json``), the one safe shape is a JSON string literal parsed in the
kernel::

    const lit = (v) => JSON.stringify(v);
    `print(notebook.render(${lit(cat)}, ${lit(fw)}, json.loads(${lit(JSON.stringify(ctx))})))`

The double ``JSON.stringify`` is the point. The inner one turns ``ctx`` into
JSON text; the outer one turns that text into a quoted, fully escaped string
literal, which Python reads as the same string (JSON string escapes are a
subset of Python's), so the kernel executes nothing but ``json.loads`` on a
string, and no quote, newline or backslash in a title can end that string.
A single ``JSON.stringify`` splices the object itself as code: ``null`` /
``true`` are Python names, and every value is one bad escape away from
being a statement. Never wrap either form in your own quotes (``'${...}'``):
the escaping is for a double-quoted literal, and a ``'`` in a title ends
yours.

Conditions
----------
A cell or fragment is kept only when every condition on its header holds:

- ``category=a,b`` / ``framework=a,b`` — the pair being rendered;
- ``single_pass=true|false`` — whether the framework is one the SDK forces to
  one cycle and one epoch (``tracebloc.training.schedule.SINGLE_PASS_FRAMEWORKS``);
- ``classes=true|false`` — whether the category has classes, i.e. is not in
  ``tracebloc.utils.constants.CLASSLESS_CATEGORIES`` (``training_classes``);
- ``flag=allow_feature_modification`` — the dataset flag is ``True`` in the
  context (the feature-interaction block);
- ``model_type=yolo`` — the picked model's ``model_type`` (YOLO's required
  custom loss).

Context
-------
``context`` maps placeholder names (``experiment_name``, ``validation_split``,
``training_classes``, ...) and the two condition keys (``model_type``,
``allow_feature_modification``) to plain Python literals. D5's environment
fills in what the context leaves out; the RFC names one variable for it,
``TRACEBLOC_DATASET_ID`` (:data:`CONTEXT_ENV_VARS`). An unknown key raises
:class:`~tracebloc.exceptions.NotebookContextError`, which is also what keeps a
credential from being rendered by mistake: no key takes one, and this module
never reads ``TRACEBLOC_TOKEN``. Values go into code as ``repr()`` of a
checked literal, so a value can never add a line or leave its string.

``cycles``, ``epochs`` and ``loss_function`` (``{"type": "standard", "value":
"mse"}``) start at the task's defaults. To run an experiment again with its own
settings, pass the values it was started with: the defaults may have changed
since. A custom loss is refused here; it is set from its ``loss.py`` file.

A value that is ``None`` (JSON ``null``), or a string that is empty or only
whitespace, is **absent**: exactly as if the key were missing. A line whose
placeholder is absent is rendered commented out, a condition key such as
``model_type`` is unset (``model_type=""`` keeps no YOLO block), and D5's
environment may still fill the key in. This is what a Run tab field left
empty, or a zoo row's ``model_type: ""``, sends. Only a top-level value is
treated this way; ``None`` or ``""`` inside a list or dict is kept as given.
A value of the wrong type -- not a plain literal -- still raises.

Template format
---------------
``# %% [markdown] name=facts`` starts a cell; ``plan`` marks the settings
cell, ``fragment`` a block appended to it, and the conditions above gate
either. A line that is exactly ``{{> name }}`` includes a block from
``_partials.tpl``, which may include another; a partial's header may carry
conditions, and its lines are kept only where they hold. ``{{ key }}`` is a
placeholder. Text before the first header is a comment for maintainers and is
not rendered.
"""

from __future__ import annotations

import json
import math
import os
import re
from collections.abc import Mapping
from functools import lru_cache
from importlib import resources
from typing import Any, TypedDict, cast

from tracebloc.exceptions import NotebookContextError, UnsupportedPairError
from tracebloc.utils.constants import CLASSLESS_CATEGORIES
from tracebloc.utils.constants import TaskCategory as Category
from tracebloc.utils.registry import legal_pairs

__all__ = [
    "CONTEXT_ENV_VAR",
    "CONTEXT_ENV_VARS",
    "FAMILIES",
    "PLAN",
    "render",
    "render_cells",
]

#: The six D9 families, each rendered from ``templates/<key>.tpl``.
FAMILIES = {
    "vision_from_scratch": (
        Category.IMAGE_CLASSIFICATION,
        Category.OBJECT_DETECTION,
        Category.SEMANTIC_SEGMENTATION,
        Category.KEYPOINT_DETECTION,
    ),
    "nlp_finetune": (
        Category.TEXT_CLASSIFICATION,
        Category.SENTENCE_PAIR_CLASSIFICATION,
        Category.MULTI_LABEL_TEXT_CLASSIFICATION,
        Category.TEXT_REGRESSION,
        Category.TOKEN_CLASSIFICATION,
    ),
    "nlp_generative": (
        Category.CAUSAL_LANGUAGE_MODELING,
        Category.SEQ2SEQ,
        Category.MASKED_LANGUAGE_MODELING,
    ),
    "embeddings": (Category.EMBEDDINGS,),
    "tabular_timeseries": (
        Category.TABULAR_CLASSIFICATION,
        Category.TABULAR_REGRESSION,
        Category.TIME_SERIES_CLASSIFICATION,
        Category.TIME_SERIES_FORECASTING,
    ),
    "survival": (Category.TIME_TO_EVENT_PREDICTION,),
}

#: Context variables read from the environment: context key -> env var.
CONTEXT_ENV_VARS = {"dataset_id": "TRACEBLOC_DATASET_ID"}

#: The environment variable holding the whole context as a JSON object, read
#: when ``context`` is ``None`` (see "Passing the context in safely").
CONTEXT_ENV_VAR = "TRACEBLOC_RENDER_CONTEXT"

#: The context key that carries the loss of the experiment being run again.
LOSS_FUNCTION = "loss_function"

#: The ``name`` of the plan cell in :func:`render_cells`.
PLAN = "plan"

_PLAN_FOOTER = "# Show the plan as it stands\ntraining.get_training_plan()"
_HEADER = re.compile(r"^# %%(?P<attrs>.*)$")
_INCLUDE = re.compile(r"^\{\{>\s*(\w+)\s*\}\}$")
_PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")
_CONDITIONS = ("category", "framework", "single_pass", "classes", "model_type", "flag")
_ATTRS = {"cell_type", "name", "plan", "fragment", "partial", *_CONDITIONS}
# Filled in from the pair, never from the context.
_DERIVED = ("category", "framework", "loss", "loss_allowed", "keep_custom")


class _Cell(TypedDict):
    """A template cell with its includes expanded: header attributes and lines.

    Each line carries the headers of the partials it came from; it is kept
    only where all of their conditions hold.
    """

    attrs: dict[str, Any]
    lines: tuple[tuple[tuple[Mapping[str, Any], ...], str], ...]


def render(category: str, framework: str, context: Mapping[str, Any] | None = None) -> str:
    """Return the plan cell's source for ``(category, framework)``.

    ``context`` defaults to the JSON object in :data:`CONTEXT_ENV_VAR`. That
    variable is fixed at pod start, so a value the user changed in the Run
    tab since then must come in through ``context=`` (see "Passing the
    context in safely"). A ``None`` or blank-string value is treated as
    absent (its line is commented out).

    Raises:
        UnsupportedPairError: the pair is not one the SDK trains.
        NotebookContextError: a context key is unknown, a value is not a plain
            literal, :data:`CONTEXT_ENV_VAR` is not a JSON object, or
            ``TRACEBLOC_DATASET_ID`` is set but blank with no ``dataset_id``
            given.
    """
    cells = render_cells(category, framework, context)
    return next(cell["source"] for cell in cells if cell["name"] == PLAN)


def render_cells(
    category: str, framework: str, context: Mapping[str, Any] | None = None
) -> list[dict[str, str]]:
    """Return every kept cell of the pair's family template, rendered.

    Each cell is ``{"name", "cell_type", "source"}``; the plan cell is named
    :data:`PLAN` and already carries its fragments. ``context`` defaults to
    :data:`CONTEXT_ENV_VAR`, which is fixed at pod start; pass anything the
    user changed since then as ``context=``. Raises as :func:`render`.
    """
    category = str(getattr(category, "value", category))
    framework = str(getattr(framework, "value", framework))
    family = _family(category, framework)
    ctx = _context(context)
    code, text = _values(category, framework, ctx)
    cells: list[dict[str, str]] = []
    plan: dict[str, str] | None = None
    for cell in _template(family):
        attrs = cell["attrs"]
        if not _applies(attrs, category, framework, ctx):
            continue
        body = "\n".join(
            line
            for guards, line in cell["lines"]
            if all(_applies(g, category, framework, ctx) for g in guards)
        )
        if attrs.get("fragment"):
            plan = _plan_cell(plan, family)
            plan["source"] += "\n\n" + _fill(body, code, text, False)
            continue
        markdown = attrs.get("cell_type") == "markdown"
        rendered = {
            "name": attrs.get("name", ""),
            "cell_type": "markdown" if markdown else "code",
            "source": _fill(body, code, text, markdown),
        }
        if attrs.get("plan"):
            plan = rendered
        cells.append(rendered)
    _plan_cell(plan, family)["source"] += "\n\n" + _PLAN_FOOTER
    return cells


def _plan_cell(plan: dict[str, str] | None, family: str) -> dict[str, str]:
    """The plan cell rendered so far; a fragment or the footer needs one."""
    if plan is None:
        raise ValueError(
            f"templates/{family}.tpl: no plan cell is kept before a fragment or its end"
        )
    return plan


def _family(category: str, framework: str) -> str:
    if (category, framework) not in legal_pairs():
        legal = sorted(f for c, f in legal_pairs() if c == category)
        hint = f"; {category!r} trains on {legal}" if legal else ""
        raise UnsupportedPairError(
            f"({category!r}, {framework!r}) is not a (category, framework) pair "
            f"the SDK trains{hint}."
        )
    return next(key for key, cats in FAMILIES.items() if category in cats)


def _applies(
    attrs: Mapping[str, Any], category: str, framework: str, ctx: Mapping[str, Any]
) -> bool:
    from tracebloc.training.schedule import SINGLE_PASS_FRAMEWORKS

    actual: dict[str, Any] = {
        "category": category,
        "framework": framework,
        "single_pass": "true" if framework in SINGLE_PASS_FRAMEWORKS else "false",
        "classes": "false" if category in CLASSLESS_CATEGORIES else "true",
        "model_type": ctx.get("model_type"),
    }
    if any(key in attrs and actual[key] not in attrs[key] for key in actual):
        return False
    return all(ctx.get(flag) is True for flag in attrs.get("flag", ()))


def _values(
    category: str, framework: str, ctx: Mapping[str, Any]
) -> tuple[dict[str, str], dict[str, str]]:
    """Placeholder values as code (``repr`` of a literal) and as display text."""
    from tracebloc.training.loss_policy import _resolve_loss_policy  # pyright: ignore[reportPrivateUsage]
    from tracebloc.training.schedule import default_schedule

    default, allowed = _resolve_loss_policy(framework, category)
    values: dict[str, Any] = {
        **default_schedule(framework, category)._asdict(),
        **ctx,
        "category": category,
        "framework": framework,
        "loss": _loss(ctx.get(LOSS_FUNCTION), default, allowed),
        "loss_allowed": list(allowed),
    }
    code = {key: repr(value) for key, value in values.items()}
    # The task's own default must not replace a loss.py; a loss that was asked for does.
    code["keep_custom"] = "" if LOSS_FUNCTION in ctx else ", keep_custom=True"
    text = {
        key: " ".join((value if isinstance(value, str) else repr(value)).split())
        for key, value in values.items()
    }
    return code, text


def _loss(given: Any, default: str, allowed: tuple[str, ...]) -> dict[str, str]:
    """The standard loss to show: the context's, else the task's default."""
    if given is None:
        return {"type": "standard", "value": default}
    loss = cast("dict[str, Any]", given) if isinstance(given, dict) else {}
    value = str(loss.get("value")).lower()
    if loss.get("type") != "standard" or value not in allowed:
        raise NotebookContextError(
            f"context['{LOSS_FUNCTION}'] must be {{'type': 'standard', 'value': <name>}} "
            f"with one of {list(allowed)}. A custom loss is set from its loss.py file."
        )
    return {"type": "standard", "value": value}


def _fill(body: str, code: Mapping[str, str], text: Mapping[str, str], markdown: bool) -> str:
    values = text if markdown else code
    lines: list[str] = []
    for line in body.split("\n"):
        missing = [key for key in _PLACEHOLDER.findall(line) if key not in values]
        line = _PLACEHOLDER.sub(lambda m: values.get(m[1], "…" if markdown else "..."), line)
        if missing and not markdown and not line.lstrip().startswith("#"):
            line = f"# {line}  # no value was given for {', '.join(missing)}"
        lines.append(line)
    return "\n".join(lines)


def _absent(value: Any) -> bool:
    """``None`` or a blank string: no value, as if the key were missing."""
    return value is None or (isinstance(value, str) and not value.strip())


def _from_env() -> dict[str, Any]:
    raw = os.environ.get(CONTEXT_ENV_VAR, "")
    if not raw.strip():
        return {}
    try:
        value = json.loads(raw)
    except ValueError as exc:
        # TODO(tracebloc/backend#9179): drop the ignore once utils/errors.py is annotated.
        from tracebloc.utils.errors import format_exception  # pyright: ignore[reportUnknownVariableType]

        raise NotebookContextError(
            f"{CONTEXT_ENV_VAR} is not valid JSON: {format_exception(exc)}"
        ) from exc
    if not isinstance(value, dict):
        raise NotebookContextError(
            f"{CONTEXT_ENV_VAR} must hold a JSON object, not {type(value).__name__}."
        )
    # A JSON object's keys are always strings.
    return cast(dict[str, Any], value)


def _context(context: Mapping[str, Any] | None) -> dict[str, Any]:
    given = _from_env() if context is None else dict(context)
    unknown = sorted(set(given) - _context_keys())
    if unknown:
        raise NotebookContextError(
            f"Unknown notebook context key(s) {unknown}; "
            f"the settings take {sorted(_context_keys())}."
        )
    for key, value in given.items():
        if not _is_literal(value):
            raise NotebookContextError(
                f"context[{key!r}] must be a plain literal: str, int, finite "
                "float, bool, None, or a list/dict of them."
            )
    # A top-level None (a JSON null) or blank string (an empty Run tab field, a
    # zoo row's ``model_type: ""``) is "no value": dropped here, so its line is
    # commented out and a condition key reads as unset.
    given = {key: value for key, value in given.items() if not _absent(value)}
    ctx: dict[str, Any] = {}
    for key, var in CONTEXT_ENV_VARS.items():
        raw = os.environ.get(var)
        if raw is None or key in given:
            continue
        if not raw.strip():
            raise NotebookContextError(f"{var} is set but blank.")
        ctx[key] = raw.strip()
    ctx.update(given)
    return ctx


def _is_literal(value: Any) -> bool:
    kind = type(cast(object, value))
    if value is None or kind in (bool, int, str):
        return True
    if kind is float:
        return math.isfinite(value)
    if kind in (list, tuple):
        return all(_is_literal(item) for item in value)
    if kind is dict:
        return all(
            type(k) in (str, int) and _is_literal(v) for k, v in value.items()
        )
    return False


@lru_cache(maxsize=None)
def _context_keys() -> frozenset[str]:
    """Every key a context may carry: the templates' own vocabulary."""
    keys: set[str] = {"model_type", LOSS_FUNCTION}
    for family in FAMILIES:
        for cell in _template(family):
            for guards, line in cell["lines"]:
                keys.update(_PLACEHOLDER.findall(line))
                keys.update(flag for g in guards for flag in g.get("flag", ()))
            keys.update(cell["attrs"].get("flag", ()))
    return frozenset(keys - set(_DERIVED))


@lru_cache(maxsize=None)
def _template(family: str) -> tuple[_Cell, ...]:
    partials: dict[str, dict[str, Any]] = {
        cell["attrs"]["partial"]: cell for cell in _parse("_partials")
    }

    def expand(body: str, guards: tuple[Mapping[str, Any], ...]) -> list[Any]:
        lines: list[Any] = []
        for line in body.split("\n"):
            include = _INCLUDE.match(line)
            if include is None:
                lines.append((guards, line))
                continue
            partial = partials[include[1]]
            conditional = any(key in partial["attrs"] for key in _CONDITIONS)
            inner = (*guards, partial["attrs"]) if conditional else guards
            lines.extend(expand(partial["body"], inner))
        return lines

    return tuple(
        {"attrs": cell["attrs"], "lines": tuple(expand(cell["body"], ()))}
        for cell in _parse(family)
    )


def _parse(name: str) -> list[dict[str, Any]]:
    source = resources.files(__name__).joinpath("templates", f"{name}.tpl")
    cells: list[dict[str, Any]] = []
    for line in source.read_text(encoding="utf-8").split("\n"):
        header = _HEADER.match(line)
        if header:
            cells.append({"attrs": _attrs(header["attrs"], name), "lines": []})
        elif cells:
            cells[-1]["lines"].append(line)
    for cell in cells:
        cell["body"] = "\n".join(cell.pop("lines")).strip("\n")
    return cells


def _attrs(raw: str, name: str) -> dict[str, Any]:
    attrs: dict[str, Any] = {}
    for token in raw.split():
        if token == "[markdown]":
            key, value = "cell_type", "markdown"
        elif "=" in token:
            key, value = token.split("=", 1)
            if key in _CONDITIONS:
                value = tuple(value.split(","))
        else:
            key, value = token, True
        if key not in _ATTRS:
            raise ValueError(f"templates/{name}.tpl: unknown cell attribute {key!r}")
        attrs[key] = value
    return attrs

