"""Client-side bound for a sub-dataset request, in RECORDS.

``LinkModelDataset.training_classes({class: n})`` asks the platform for a
sub-dataset of a linked dataset. Its per-class bound is
``dataset_meta['count']['label']`` — the dataset's label aggregate, in
whatever unit the ingestor denominated it. The platform then *satisfies* the
request with a draw of whole RECORDS. Those are two different numbers whenever
the labels do not partition the records:

* **token_classification** — ``count.label`` is a TAG-OCCURRENCE histogram.
  data-ingestors ``Database.get_tag_counts`` explodes each row's
  whitespace-joined BIO tag sequence and weights every tag by that row's
  count, so the aggregate counts tokens while one record is one sequence row —
  roughly 15 tags per row in practice.
* **object_detection** — ``count.label`` is a per-image BOX histogram
  (data-ingestors ``utils/od_label_semantics``) while one record is one image.

backend#3257 closed the platform half of that split: a sub-dataset request
whose TOTAL exceeds ``dataset_meta['total']`` (the RECORD count) is now
refused with a 400 instead of being admitted and silently clamped to the
records that exist. The SDK's own bound stayed per-class and in the label
unit, so it would still bless a request the platform now refuses — the SDK
says yes, the platform says 400, and the user has no way to see why. This
module is the client half of the same bound.

THE TWO BOUNDS ARE THE SAME NUMBER, BY ARITHMETIC AND NOT BY PROSE. The
platform bounds against ``dataset_meta['total']``; the SDK has no such field,
but it does have the check-model response's ``total_images``, and in the
backend those are built from one helper over one summary:

* ``common/utils/dataset_utils.create_dataset_from_summary`` writes
  ``total = record_count`` and stores that same ``record_count`` on the edge's
  own summary entry; ``combine_datasets`` writes
  ``total = sum(_edge_record_count(edge) for edge in merged_summary)``.
* ``global_model/services/link_model_service.link_model_with_dataset`` builds
  ``total_images`` as ``{edge: _edge_record_count(edge_data)}`` over that same
  summary, dropping only edges whose count is ``0`` — which
  contribute ``0`` to a sum.

So ``sum(total_images.values()) == dataset_meta['total']`` for every dataset,
and this bound admits and refuses exactly what the platform admits and
refuses. That includes a legacy dataset carrying no explicit ``record_count``:
there ``_edge_record_count`` falls back to the label sum on both sides, the
label sum *is* the stored ``total``, and so this check is inert exactly where
the platform's is.

It needs NO per-category unit table, which is the point — the same property
the platform relies on. Where labels partition records the per-class bound
already implies this one and it can never fire; it bites exactly where they do
not, which is discovered from the numbers rather than declared in a list that
has to be kept in sync with the ingestor.

The same record total is what the link output prints as ``totalDatasetSize``,
and ``training_dataset_size`` -- the sum of the request, sent in
the sub-dataset payload and shown by the web app -- is a draw of that many
records. Both are data items, never tags or boxes.
"""

from __future__ import annotations

import numbers
from typing import Any, Optional, cast

from tracebloc.utils.constants import CLASSLESS_CATEGORIES

# A dataset with no class labels (causal / masked language modeling, seq2seq,
# embeddings, regression, forecasting) links as ONE class whose name is the
# empty string: ``allClasses: {'': 11983}``. ``training_size(n)`` is the
# documented way to sub-set it; it sends ``{UNLABELLED_CLASS: n}``, the same
# request ``training_classes({"": n})`` sends (tracebloc-py-package#766).
UNLABELLED_CLASS = ""

# On patient data a count under 10 leaves the secure environment as this text,
# and a sum that takes one in is None; tests/test_held_counts.py holds it to the
# backend's DatasetMeta schema. The client counts the rows; no number stands in.
BELOW_FLOOR = "<10"


def _as_dict(value: object) -> dict[Any, Any] | None:
    """``value`` when it is a dict, its keys and counts read as given; else ``None``."""
    return cast("dict[Any, Any]", value) if isinstance(value, dict) else None


def is_held(count: Any) -> bool:
    """A count no number states: ``BELOW_FLOOR``, or ``None``."""
    return count is None or count == BELOW_FLOOR


def any_held(*count_maps: Any) -> bool:
    """True when a value of any ``{key: count}`` map in ``count_maps`` is held."""
    maps = (_as_dict(c) for c in count_maps)
    return any(is_held(n) for c in maps if c is not None for n in c.values())


def whole_class_error(request: Any, class_names: Any) -> Optional[str]:
    """Message when ``request`` does not take each held class whole, or ``None``.

    A held class is requested as ``BELOW_FLOOR``: all of its data items on each
    edge. A number for it, or ``BELOW_FLOOR`` for a class with a count, is
    refused naming the class, as the platform refuses it.
    """
    if (requested := _as_dict(request)) is None or (classes := _as_dict(class_names)) is None:
        return None
    asked = [k for k in classes if k in requested]
    partial = sorted(
        str(k) for k in asked if is_held(classes[k]) and requested[k] != BELOW_FLOOR
    )
    misplaced = sorted(
        str(k) for k in asked if not is_held(classes[k]) and requested[k] == BELOW_FLOOR
    )
    if partial:
        return (
            f"training_classes: {', '.join(partial)} can only be requested whole: "
            f'on patient data their count is "{BELOW_FLOOR}" in at least one '
            f'secure environment. Give "{BELOW_FLOOR}" for each to train on all of '
            f"its data items.\n"
        )
    if misplaced:
        return (
            f"training_classes: {', '.join(misplaced)} have a count, so give a "
            f'number of data items for each: "{BELOW_FLOOR}" requests a whole '
            f"class whose count is too small to show.\n"
        )
    return None


def is_unlabelled(class_names: Any) -> bool:
    """True when the dataset's only class is the unnamed one."""
    return list(_as_dict(class_names) or ()) == [UNLABELLED_CLASS]


def sizing_classes(class_names: Any, category: Any, total_images: Any) -> Any:
    """The class counts a sub-dataset request on this dataset is checked against.

    A dataset of a CLASSLESS category may be registered with NO class counts at
    all, ``{}`` instead of ``{'': N}``: data-ingestors' passthrough label policy
    drops the blank label key, so a causal LM set links with
    ``count.label == {}`` (tracebloc-py-package#947, prod datasets 982/983).
    That is still a dataset without class labels, and ``is_unlabelled`` needs
    its one unnamed class, so read it as ``{'': <record total>}``. The category
    gate keeps a labelled dataset whose counts are merely missing out of it; an
    unreadable record total leaves ``class_names`` as it is, and a held one
    (``is_held``) reads as ``{'': None}``.
    """
    if category in CLASSLESS_CATEGORIES and class_names == {}:
        if any_held(total_images):
            return {UNLABELLED_CLASS: None}
        records = dataset_record_total(total_images)
        if records is not None:
            return {UNLABELLED_CLASS: records}
    return class_names


def labelled_size_error(class_names: Any) -> str:
    """Message for ``training_size()`` called on a dataset WITH class labels."""
    names = sorted(str(k) for k in _as_dict(class_names) or ())
    example = ", ".join(f"'{name}': 30" for name in names[:2]) or "'<class>': 30"
    return (
        f"training_size: training_size() is for datasets without class labels. "
        f"This dataset's classes are: {', '.join(names) or '(none listed)'}. "
        f"Pick a number of data items per class with "
        f"training_classes({{{example}}}) instead, or call "
        f"reset_training_plan() to train on the whole dataset.\n"
    )


def _size_bounds(class_names: Any, total_images: Any) -> Optional[tuple[int, int]]:
    """``(floor, ceiling)`` for ``training_size`` on an unlabelled dataset.

    The bounds ``training_classes`` applies to the single unnamed class: the
    per-class floor, and the smaller of the class count and the record total.
    ``None`` when the count cannot be read (``training_classes`` decides).
    """
    try:
        available = int(class_names[UNLABELLED_CLASS])
    except (KeyError, TypeError, ValueError):
        return None
    record_total = dataset_record_total(total_images)
    ceiling = available if record_total is None else min(available, record_total)
    return class_floor(available), ceiling


def no_size_error(class_names: Any, total_images: Any) -> Optional[str]:
    """Message when NO ``training_size(n)`` call can succeed on this dataset.

    Labelled datasets, unlabelled ones too small to sub-set, and held ones
    (``is_held``), which are used whole. The facade records these with
    ``__print_error``, so ``start()`` is BLOCKED: a size the user asked for that
    cannot be applied must never start a run on the whole dataset
    (tracebloc-py-package#947 trained on 11,983 rows where 300 were asked for).
    Each message names the way out, ``reset_training_plan()``, which clears the
    refusal; a later successful ``training_classes`` does too.
    """
    if not is_unlabelled(class_names):
        return labelled_size_error(class_names)
    if is_held(class_names[UNLABELLED_CLASS]):
        return (
            f'training_size: on patient data this dataset\'s count is "{BELOW_FLOOR}" '
            f"in at least one secure environment, so it can only be used whole. "
            f"Call reset_training_plan(), then start() without training_size().\n"
        )
    bounds = _size_bounds(class_names, total_images)
    if bounds is not None and bounds[0] > bounds[1]:
        return (
            f"training_size: this dataset holds only {bounds[1]} data items, too "
            f"few to sub-set. Train on the whole dataset: call "
            f"reset_training_plan(), then start() without training_size().\n"
        )
    return None


def size_error(size: Any, class_names: Any, total_images: Any) -> Optional[str]:
    """Message refusing ``training_size(size)`` on an UNLABELLED dataset.

    ``None`` when ``size`` is admissible. Checked HERE, before delegating to
    ``training_classes``, so a bad ``size`` is reported in data items, not
    "images for class ''". A correctable mistake: the facade records it with
    ``__print_error`` and a later good call clears it.
    """
    if isinstance(size, bool) or not isinstance(size, numbers.Integral):
        return (
            f"training_size: the number of data items must be an integer, "
            f"got {type(size).__name__}\n"
        )
    bounds = _size_bounds(class_names, total_images)
    if bounds is not None and not bounds[0] <= int(size) <= bounds[1]:
        return (
            f"training_size: please provide a number of data items from "
            f"{bounds[0]} to {bounds[1]}, got {int(size)}\n"
        )
    return None


def resolved_error(data_per_edge: Any, request: Any) -> Optional[str]:
    """Message when the platform resolved a non-empty request to NO data items.

    The ``recalculate_image_count_per_edge`` answer is what the edges will
    actually draw. A total of 0 for a request of more than 0 means the
    sub-dataset cannot be applied as asked: the edges would draw no rows. It is
    refused, so ``start()`` is blocked (tracebloc-py-package#947). ``None`` when
    either side cannot be read: the answer is then applied as before.
    """
    try:
        resolved = sum(int(n) for n in data_per_edge.values())
        requested = sum(int(n) for n in request.values())
    except (AttributeError, TypeError, ValueError):
        return None
    if resolved > 0 or requested <= 0:
        return None
    return (
        f"training_classes: the platform found none of the {requested} data "
        f"items requested on this dataset's edges, so this sub-dataset cannot be "
        f"applied. Call reset_training_plan() to train on the whole dataset.\n"
    )


def dataset_record_total(total_images: Any) -> Optional[int]:
    """The dataset's RECORD count from a check-model ``total_images`` map.

    ``None`` — a LOUD third state, never folded into a number — when the count
    cannot be read: ``total_images`` is not a mapping, is empty, holds a
    non-integer, or sums to something non-positive. ``None`` means "no
    client-side bound", not "zero records"; a caller must not treat it as a
    refusal. Returning ``0`` here would refuse every request on a dataset
    whose metadata this SDK simply could not parse.

    ``bool`` is a subclass of ``int`` and is not a count, so it declines too —
    the same stance ``training_classes`` takes on the request values.
    """
    if not (counts := _as_dict(total_images)):
        return None
    total = 0
    for count in counts.values():
        if isinstance(count, bool) or not isinstance(count, int):
            return None
        total += count
    return total if total > 0 else None


def class_floor(num_images: int) -> int:
    """The smallest per-class count ``training_classes`` will admit.

    Stated here rather than restated at each site, because two things now need
    to agree on it: the per-class check itself, and the unsatisfiable-dataset
    diagnostic below. ``training_classes`` compares ``least_data < value``, so
    the floor is one ABOVE ``least_data`` — 6 for a class with more than five
    items, 2 otherwise. Getting that off by one would make the diagnostic fire
    on datasets that are in fact usable.
    """
    least_data = 5 if num_images > 5 else 1
    return least_data + 1


def dataset_error(class_names: Any, total_images: Any) -> Optional[str]:
    """Message when NO request can satisfy both bounds at once.

    The per-class floor and the record-count ceiling are independent, and for a
    dataset whose labels do not partition its records they can exclude each
    other entirely: three classes over twelve rows forces a minimum request of
    18 against a ceiling of 12, so every possible call is refused. Before this
    the user saw only a per-attempt "over-ask" message and could keep lowering
    the numbers forever, because the floors were what made it impossible.

    EACH IMPOSSIBLE CLASS CARRIES ITS OWN FLOOR, and the shared wording it
    replaced was wrong on every render. It chose between "one item" and "five
    items" from ``max(floors.values())`` over ALL classes while the sentence
    named only the impossible ones — and a floor-6 class can never BE
    impossible, since ``class_floor`` returns 6 only when ``available > 5`` and
    impossibility needs ``6 > available``, which has no integer solution.
    Verified by enumeration: the only impossible counts are 0 and 1, both with
    floor 2. So one large class in the dataset made every such message claim
    "more than five items" about a class needing more than one.

    BOTH MESSAGES NAME ``reset_training_plan()`` DELIBERATELY. This refusal
    goes through ``__print_error``, which sets ``__eligibility_passed = False``,
    so telling the user to "use the whole dataset" while leaving ``start()``
    blocked is advice they cannot follow. ``reset_training_plan()`` restores
    eligibility — verified by driving it, not assumed — so naming it makes the
    instruction actionable. Whether this path should wedge eligibility at all is
    a wider question about the shared error accumulator.

    ``None`` — never a refusal — when either side cannot be read, matching
    ``dataset_record_total``'s stance: no client-side bound rather than a
    guess. Also ``None`` when the dataset IS satisfiable, so this adds no
    refusal of its own.
    """
    record_total = dataset_record_total(total_images)
    if record_total is None or not (classes := _as_dict(class_names)):
        return None
    floors: dict[Any, int] = {}
    impossible: list[str] = []
    for class_name, num_images in classes.items():
        # COERCE, DON'T DECLINE.
        # `training_classes` reads these same values through
        # `int(self.__class_names[class_name])`, and that cast exists precisely
        # because the check-model payload can deliver them as strings. Requiring
        # a real `int` here made this diagnostic silently vanish on exactly the
        # datasets the cast was added for — stricter than the path it models,
        # which is the wrong direction for a message whose absence is invisible.
        # `bool` is still refused: it is an `int` subclass and not a count.
        if isinstance(num_images, bool):
            return None
        try:
            available = int(num_images)
        except (TypeError, ValueError):
            return None
        floors[class_name] = class_floor(available)
        # A FLOOR ABOVE THE CLASS'S OWN COUNT IS UNSATISFIABLE ON ITS OWN.
        # `training_classes` requires `least_data < value <= num_images`, so a
        # class holding ONE item needs `1 < value <= 1` — impossible — while its
        # floor is 2 and sums harmlessly under the record count. Summing floors
        # alone therefore called such a dataset satisfiable and sent the user back
        # to the per-attempt over-ask message this diagnostic exists to replace.
        if floors[class_name] > available:
            impossible.append(
                f"{class_name} holds only {available} but needs more than "
                f"{floors[class_name] - 1}"
            )
    return _unsatisfiable_message(record_total, floors, impossible)


def _unsatisfiable_message(
    record_total: int, floors: dict[Any, int], impossible: list[str]
) -> str | None:
    """Why no request can meet the floors, or None when one can."""
    minimum = sum(floors.values())
    if impossible:
        return (
            f"training_classes: this dataset cannot be sub-set. "
            f"{'; '.join(impossible)} — so no request can satisfy that class "
            f"at all. "
            f"Use the whole dataset instead: call reset_training_plan() to clear "
            f"this failed attempt, then start() without calling training_classes "
            f"at all."
        )
    if minimum <= record_total:
        return None
    parts = ", ".join(f"{name} >= {floor}" for name, floor in sorted(floors.items()))
    return (
        f"training_classes: this dataset cannot be sub-set. Every class needs at "
        f"least its own floor ({parts}), totalling {minimum}, but the dataset "
        f"holds only {record_total} data items — so no combination of per-class "
        f"counts can satisfy both. Lowering the numbers cannot help. Use the "
        f"whole dataset instead: call reset_training_plan() to clear this failed "
        f"attempt, then start() without calling training_classes at all — or ask "
        f"for a dataset with more data items per class."
    )


def class_set_error(request: Any, class_names: Any) -> Optional[str]:
    """Message when the request's classes are not exactly the dataset's.

    BOTH HALVES IN ONE MESSAGE, because a typo produces both and the halves
    used to be reported by different code at different times.
    `training_classes`'s per-class loop returns on the FIRST missing class, so
    a misspelled name — which leaves a real class missing AND a stray key
    present — got the generic "must contain all classes" message while the
    specific "`I-PERR` is not a class in this dataset" never ran. That message
    existed for the typo case and was unreachable in precisely that case:

        {"B-PER": 6, "I-PERR": 6}             -> "must contain all classes"
        {"B-PER": 6, "I-PER": 6, "I-PERR": 6} -> "I-PERR is not a class ..."

    Naming the unknown key alongside the missing one is what makes a typo
    diagnosable from the message rather than by comparing two lists by eye.
    """
    if (requested := _as_dict(request)) is None or (classes := _as_dict(class_names)) is None:
        return None
    missing = sorted(str(k) for k in classes if k not in requested)
    unknown = sorted(str(k) for k in requested if k not in classes)
    if not missing and not unknown:
        return None
    if is_unlabelled(class_names):
        # No class to name: the one class is unnamed. Point at the call that
        # needs no name (tracebloc-py-package#766).
        return (
            f"training_classes: this dataset has no class labels, so there is "
            f"no class {', '.join(repr(k) for k in unknown) or 'to pick'}. To "
            f"train on part of it, use training_size(n) with the number of "
            f"data items, e.g. training_size(300).\n"
        )
    known = ", ".join(sorted(str(k) for k in classes))
    parts = ["training_classes: the request must name exactly this dataset's classes."]
    if unknown:
        parts.append(
            f"Not a class in this dataset: {', '.join(unknown)}."
            + (" A misspelled class name shows up here." if missing else "")
        )
    if missing:
        parts.append(f"Missing from the request: {', '.join(missing)}.")
    parts.append(
        f"The dataset's classes are: {known}. Customisation in terms of "
        f"classes is not allowed."
    )
    return " ".join(parts) + "\n"


def request_error(request: Any, class_names: Any, total_images: Any) -> Optional[str]:
    """The first thing wrong with ``request``, or ``None`` if nothing is.

    One entry point rather than three call sites, because
    ``linking/model_dataset.py`` sits at its committed line budget and that budget
    only ratchets DOWN — three separate guard blocks there would have cost 22
    lines against one line of slack. Chaining them here keeps the facade's diff
    net-zero and puts the whole request-validation contract in one place, which
    is where a reader looking for "what makes a sub-dataset request invalid"
    would expect to find it.

    ORDER IS DELIBERATE, cheapest and most structural first:

      1. keys the dataset does not have — a request naming something else is
         wrong regardless of the numbers, and summing it first produces a total
         the user never asked for;
      2. a dataset no request can satisfy — structural, so saying it before
         quibbling with the numbers is what stops the user lowering figures
         that were never the problem;
      3. the over-ask itself.

    Runs AFTER the per-class loop, which is what coerces NumPy integer scalars
    to ``int``. ``record_total_error`` declines on a non-``int`` value, so
    calling it before that coercion would disable the bound for exactly the
    ``value_counts().to_dict()`` input this SDK documents as the common case.
    """
    return class_set_error(request, class_names) or record_total_error(
        request, total_images
    )


def record_total_error(request: Any, total_images: Any) -> Optional[str]:
    """Message refusing ``request`` when its total exceeds the record count.

    ``None`` when the request fits, or when either side cannot be read — the
    platform stays the authority, and it refuses the same request on
    arrival, so declining here costs a clearer message and nothing else.

    Every value of ``request`` must already be an ``int``: a partial sum
    under-counts and would bless a request the platform then refuses, which is
    the exact confusion this check exists to remove. ``training_classes``
    rejects a non-integer count before it gets here; this declines rather than
    guesses if that ever stops being true, mirroring the platform's own
    ``_sum_requested``.
    """
    record_total = dataset_record_total(total_images)
    if record_total is None or (counts := _as_dict(request)) is None:
        return None
    requested = 0
    for count in counts.values():
        if isinstance(count, bool) or not isinstance(count, int):
            return None
        requested += count
    if requested <= record_total:
        return None
    return (
        f"training_classes: requested per-class counts total {requested}, which "
        f"exceeds the {record_total} data items this dataset holds. A selection "
        f"is drawn in whole data items, so a total above the item count cannot "
        f"be satisfied and the platform refuses it. The per-class figures shown "
        f"for this dataset may count annotations (tags / bounding boxes) rather "
        f"than data items, several per item, so their sum is not a budget.\n"
    )
