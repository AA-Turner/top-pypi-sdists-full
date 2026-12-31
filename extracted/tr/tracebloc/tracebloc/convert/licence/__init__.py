"""A model's licence: read, stopped or recorded, and confirmed by the peer.

:func:`read_licence` is the converter's licence hook. It reads every source a
model declares its licence in, stops weights whose terms forbid redistribution
(:data:`STOP_LIST`) and returns the licence of the first source in
:data:`SOURCES` order. :func:`confirm_licence` records the peer's confirmation
that they may use the weights in a data owner's environment, and
:func:`require_confirmation` refuses to upload a converted model without it.

Stdlib only: the model card's front matter is read by :func:`front_matter`, and
licence names are normalised to SPDX ids by :mod:`tracebloc.convert.licence.spdx`.
"""

from __future__ import annotations

import getpass
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, cast

from tracebloc.console.logger import say
from tracebloc.convert.interfaces import (
    ConversionInput,
    ConversionRefusedError,
    Licence,
    LicenceConfirmation,
    Provenance,
    Recognition,
    RefusalCause,
    ValueSource,
)
from tracebloc.convert.licence.spdx import (
    CC_VERSIONS,
    SPDX,
    cc_families_in,
    cc_family,
    identify,
    spdx_id,
)
from tracebloc.exceptions import ModelValidationError


@dataclass(frozen=True)
class StopList:
    """Terms that stop an upload: Creative Commons families, and gating phrases.

    A family stops at every version and port, and whatever spelling names it.
    """

    families: frozenset[str]
    terms: tuple[re.Pattern[str], ...]

    @property
    def licences(self) -> frozenset[str]:
        """The families' versioned SPDX ids."""
        return frozenset(f"{f}-{v}" for f in self.families for v in CC_VERSIONS)


#: Weights under these terms stop before upload while tracebloc's rule for them is
#: under review; that rule replaces this one value. NoDerivatives forbids sharing
#: an adaptation, which training produces. NC and SA licences upload once confirmed.
STOP_LIST = StopList(
    families=frozenset({"CC-BY-ND", "CC-BY-NC-ND"}),
    terms=(
        re.compile(r"\bnot\s+(?:to\s+)?(?:re)?distribute\b", re.IGNORECASE),
        re.compile(
            r"\b(?:may|must|shall|can)\s*not\s+be\s+(?:re)?distributed\b",
            re.IGNORECASE,
        ),
        re.compile(r"\bno\s+redistribution\b", re.IGNORECASE),
        re.compile(
            r"\b(?:re)?distribution\b[^.]{0,60}?\bis\s+(?:not\s+(?:permitted|allowed)"
            r"|prohibited|forbidden)\b",
            re.IGNORECASE,
        ),
    ),
)

#: Sentences of the standard free licences that match :data:`STOP_LIST` but grant
#: sharing: GPL-2.0 and LGPL-2.1 section 7 ("If you cannot distribute so as to
#: satisfy ... you may not distribute"), OFL's "under any other license".
CONDITIONAL_CLAUSES = (
    re.compile(r"\bif\s+you\s+cannot\s+distribute\b", re.IGNORECASE),
    re.compile(r"\bdistributed\s+under\s+any\s+other\s+licen[cs]e\b", re.IGNORECASE),
)

#: Where a licence is read, highest precedence first.
SOURCES = (
    "README.md license",
    "config.json license",
    "config.json pretrained_cfg license",
    "the family's record",
    "LICENSE file",
)

CARD = "README.md"
CONFIG = "config.json"
LICENCE_FILES = ("LICENSE", "LICENCE", "COPYING")
#: The family's recorded licence, in ``Recognition.values``.
FAMILY_VALUE = "licence"
#: A model card's ``license`` that names no licence.
_NO_LICENCE = frozenset({"", "unknown", "none", "null", "~"})
_EXCERPT = 300


@dataclass(frozen=True)
class _Found:
    """One source's declaration: the licence it names and where it was read.

    ``text`` is the excerpt the report records; ``body`` the whole text judged.
    """

    name: str | None
    text: str
    provenance: Provenance
    body: str = ""

    @property
    def spdx(self) -> bool:
        return self.name is not None and self.name in SPDX

    @property
    def raw(self) -> str:
        """The declaration as written, judged whether or not it was named."""
        return self.body or self.text


def _declared(text: str, provenance: Provenance) -> _Found:
    named = spdx_id(text) or cc_family(text) or text.strip()
    return _Found(named, _excerpt(text), provenance, body=text)


def _excerpt(text: str) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= _EXCERPT else text[: _EXCERPT - 1] + "…"


def _uncomment(value: str) -> str:
    """A plain scalar without its trailing ``# comment``; a quoted one as it is."""
    return value if value[:1] in "'\"" else value.split(" #")[0].rstrip()


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def front_matter(text: str) -> dict[str, Any]:
    """A model card's YAML front matter, read for its top-level keys.

    A scalar is a ``str``, a block list a ``list`` of ``str``, and anything
    nested (a mapping, a block of text) its lines joined into one ``str``.
    A card whose front matter is not closed has none.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    raw: dict[str, list[str]] = {}
    key = None
    for line in lines[1:]:
        if line.strip() in ("---", "..."):
            break
        if line.lstrip().startswith("#"):
            continue
        match = re.match(r"^([A-Za-z_][\w-]*)\s*:(?:\s+(.*)|)$", line)
        if match and not line[0].isspace():
            key = match.group(1)
            raw[key] = [_uncomment((match.group(2) or "").strip())]
        elif key is not None and line.strip():
            raw[key].append(line.strip())
    else:
        return {}
    card: dict[str, Any] = {}
    for name, (first, *rest) in raw.items():
        if first in ("", "|", ">", "|-", ">-", "|+", ">+"):
            if rest and all(item.startswith("- ") for item in rest):
                card[name] = [_unquote(item[2:].strip()) for item in rest]
            else:
                card[name] = " ".join(rest)
        else:
            card[name] = _unquote(" ".join([first, *rest]))
    return card


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _read_config(folder: Path) -> Mapping[str, Any]:
    import json

    try:
        config = json.loads(_read_text(folder / CONFIG) or "null")
    except ValueError:
        return {}
    return cast("dict[str, Any]", config) if isinstance(config, dict) else {}


def _from_card(card: Mapping[str, Any]) -> list[_Found]:
    declared = card.get("license")
    names = cast("list[object]", declared) if isinstance(declared, list) else [declared]
    where = Provenance(ValueSource.REPO_FILE, SOURCES[0])
    found: list[_Found] = []
    for name in names:
        if not isinstance(name, str) or name.strip().lower() in _NO_LICENCE:
            continue
        if name.strip().lower() == "other":
            named = card.get("license_name")
            link = card.get("license_link")
            text = f"other: {named or 'unnamed'}" + (f" ({link})" if link else "")
            if isinstance(named, str) and named.strip():
                named = spdx_id(named) or cc_family(named) or named.strip()
                found.append(_Found(named, text, where))
                continue
            found.append(_Found(None, text, where))
            continue
        found.append(_declared(name, where))
    return found


def _from_config(config: Mapping[str, Any]) -> list[_Found]:
    found: list[_Found] = []
    cfg: object = config.get("pretrained_cfg")
    cfg = cast("Mapping[str, Any]", cfg) if isinstance(cfg, Mapping) else {}
    for declared, detail in (
        (config.get("license"), SOURCES[1]),
        (cfg.get("license"), SOURCES[2]),
    ):
        if isinstance(declared, str) and declared.strip().lower() not in _NO_LICENCE:
            found.append(_declared(declared, Provenance(ValueSource.MODEL, detail)))
    return found


def _from_family(recognition: Recognition | None) -> list[_Found]:
    sourced = recognition.values.get(FAMILY_VALUE) if recognition else None
    if sourced is None or not isinstance(sourced.value, str):
        return []
    if sourced.value.strip().lower() in _NO_LICENCE:
        return []
    return [_declared(sourced.value, sourced.provenance)]


def licence_file(folder: Path) -> Path | None:
    """The folder's licence file, ``LICENSE`` or one of its spellings."""
    for path in sorted(folder.iterdir()) if folder.is_dir() else ():
        if path.name.upper().split(".")[0] in LICENCE_FILES and path.is_file():
            return path
    return None


def _from_file(folder: Path) -> list[_Found]:
    path = licence_file(folder)
    text = _read_text(path).strip() if path is not None else ""
    if path is None or not text:
        return []
    where = Provenance(ValueSource.REPO_FILE, path.name)
    return [_Found(identify(text), _excerpt(text), where, body=text)]


def _folder(source: ConversionInput) -> Path | None:
    """Where the model's files are: the folder given, or the given file's folder."""
    if source.path is None:
        return None
    return source.path if source.path.is_dir() else source.path.parent


def _gated(card: Mapping[str, Any]) -> bool:
    gated = str(card.get("gated", "")).strip().lower()
    return gated not in ("", "false", "no", "0") or any(
        key.startswith("extra_gated") for key in card
    )


#: Where a statement ends: a full stop, ``;``, a blank line or a list bullet. A bare
#: newline does not, since licence texts wrap sentences mid-line.
_STATEMENT_RULE = r"[.;]|\n\s*\n|\n\s*(?:[-*\u2022]|\d+[.)])\s"
_CLAUSE_END = re.compile(rf"{_STATEMENT_RULE}|,")
_STATEMENT_END = re.compile(_STATEMENT_RULE)
_IF_CLAUSE = re.compile(r"\s*if\b", re.IGNORECASE)


def _conditional(text: str, statement: int, start: int, end: int) -> bool:
    """Whether the clause ``start:end`` is conditional: it holds a conditional phrase,
    or follows an ``if`` clause of its own statement (``If ..., then you may not``)."""
    if any(c.search(text, start, end) for c in CONDITIONAL_CLAUSES):
        return True
    clause = statement
    for cut in _CLAUSE_END.finditer(text, statement, start):
        if _IF_CLAUSE.match(text, clause) and any(
            c.search(text, clause, cut.start()) for c in CONDITIONAL_CLAUSES
        ):
            return True
        clause = cut.end()
    return False


def _forbidding_term(text: str) -> str | None:
    for pattern in STOP_LIST.terms:
        for match in pattern.finditer(text):
            start = text.rfind(".", 0, match.start()) + 1
            end = text.find(".", match.end())
            end = len(text) if end < 0 else end
            sentence = text[start:end]
            hard = list(_STATEMENT_END.finditer(text, start, match.start()))
            statement = hard[-1].end() if hard else start
            cuts = list(_CLAUSE_END.finditer(text, statement, match.start()))
            clause_start = cuts[-1].end() if cuts else statement
            after = _CLAUSE_END.search(text, match.end(), end)
            clause_end = after.start() if after else end
            if not _conditional(text, statement, clause_start, clause_end):
                return _excerpt(sentence)
    return None


def _shown(source: ConversionInput) -> str:
    if source.path is not None:
        return source.path.name
    return type(source.live_object).__name__


def _stops(declared: str | None) -> bool:
    """Whether a declared licence, as recorded or as written, is on the stop list."""
    return cc_family(declared) in STOP_LIST.families


def _stop(source: ConversionInput, found: list[_Found], card: Mapping[str, Any]) -> None:
    """Raise the one refusal for terms :data:`STOP_LIST` names, else return."""
    under_review = (
        "tracebloc's rule for weights under such terms is under review, and until "
        "it is decided they are not uploaded"
    )
    gating = " ".join(str(v) for k, v in card.items() if k.startswith("extra_gated"))
    terms = _Found(
        None, "", Provenance(ValueSource.REPO_FILE, f"{CARD} gating"), gating
    )
    for item in [*found, terms]:
        # The whole licence text too: a LICENSE file can name code and weights apart.
        named = next(
            (
                found_family
                for found_family in (
                    item.name,
                    *sorted(cc_families_in(item.raw)),
                )
                if _stops(found_family)
            ),
            None,
        )
        if named is not None:
            raise ConversionRefusedError(
                RefusalCause.LICENCE,
                f"{_shown(source)} is licensed {named} "
                f"({item.provenance.detail}), which forbids redistributing the "
                f"weights; {under_review}",
            )
    declared = [(i.provenance.detail, i.raw) for i in found]
    for where, text in [(CARD, gating), *declared]:
        term = _forbidding_term(text)
        if term is not None:
            named = found[0].name if found and found[0].name else "no named licence"
            raise ConversionRefusedError(
                RefusalCause.LICENCE,
                f"{_shown(source)} ({named}) has terms in its {where} that forbid "
                f'redistributing the weights ("{term}"); {under_review}',
            )


#: The licence of a model none of :data:`SOURCES` declares one for.
NONE_FOUND = Provenance(ValueSource.DEFAULT, "no licence found")


def read_licence(source: ConversionInput, recognition: Recognition | None) -> Licence:
    """The model's licence and gating, from every source in :data:`SOURCES`.

    Every source is judged against :data:`STOP_LIST`, not only the one
    recorded: terms that forbid redistribution raise :class:`ConversionRefusedError`.
    Runs before anything is written, and reads no file outside the model's folder.
    """
    folder = _folder(source)
    card: Mapping[str, Any] = front_matter(_read_text(folder / CARD)) if folder is not None else {}
    config: Mapping[str, Any] = _read_config(folder) if folder is not None else {}
    found = _from_card(card) + _from_config(config) + _from_family(recognition)
    found += _from_file(folder) if folder is not None else []
    _stop(source, found, card)
    gated = _gated(card)
    if not found:
        return Licence(None, gated, NONE_FOUND)
    first = found[0]
    return Licence(first.name, gated, first.provenance, first.spdx, first.text)


def terms(licence: Licence) -> str | None:
    """The licence by name; for one read but not named, where its terms are."""
    if licence.name is not None:
        return licence.name
    if licence.provenance == NONE_FOUND:
        return None
    return f"the terms in {licence.provenance.detail}"


def statement(licence: Licence) -> str:
    """The sentence the peer confirms: may use, or, with no licence found, own."""
    named = terms(licence)
    if named is None:
        return (
            "I own these weights, or may use them in a data owner's secure environment."
        )
    return (
        f"I may use these weights, under {named}, in a data owner's secure environment."
    )


#: What the peer passes: ``True`` to confirm, or a callable that asks them; or an
#: earlier confirmation, kept for a rebuild of the same model.
Confirmation = bool | Callable[[Licence], bool] | LicenceConfirmation | None


def _who() -> str:
    try:
        return getpass.getuser()
    # No login name: OSError from 3.13; before, KeyError (a uid not in the
    # password database) or ImportError (no ``pwd`` module).
    except (OSError, KeyError, ImportError):
        return "unknown"


def confirm_licence(
    licence: Licence | None, confirmed: Confirmation, by: str | None = None
) -> Licence | None:
    """``licence`` with the peer's confirmation recorded, when they gave it.

    ``by`` defaults to the local login. An earlier confirmation is kept only
    while it confirms this licence's sentence, so a changed licence asks again.
    """
    if licence is None:
        return None
    if isinstance(confirmed, LicenceConfirmation):
        same = confirmed.statement == statement(licence)
        return replace(licence, confirmation=confirmed) if same else licence
    asked = callable(confirmed)
    if not (confirmed(licence) if asked else confirmed is True):
        return licence
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    record = LicenceConfirmation(
        by=by or _who(),
        at=at,
        via="asked" if asked else "argument",
        statement=statement(licence),
    )
    return replace(licence, confirmation=record)


def licence_line(licence: Licence) -> str:
    """The one line the upload prints about the licence."""
    named = terms(licence) or "none found"
    gated = ", gated" if licence.gated else ""
    where = f" (from {licence.provenance.detail})" if licence.name else ""
    record = licence.confirmation
    if record is None:
        return f"Licence: {named}{gated}{where}; not confirmed."
    return f"Licence: {named}{gated}{where}; confirmed by {record.by} at {record.at}."


def ask_to_confirm(licence: Licence, ask: Callable[[str], str] = input) -> bool:
    """Ask the peer to confirm, in an IPython session only; anywhere else, ``False``.

    Never asks outside IPython, so a script or a server never waits on input.
    """
    try:
        # IPython is optional: only a notebook has it.
        from IPython import get_ipython  # pyright: ignore[reportMissingImports, reportUnknownVariableType]
    except ImportError:
        return False
    if get_ipython() is None:
        return False
    say(licence_line(licence))
    answer = ask(f"{statement(licence)} Confirm? [y/N] ")
    return answer.strip().lower() in ("y", "yes")


def require_confirmation(licence: Licence | None, report: Path | None) -> None:
    """Raise unless the peer confirmed they may use a converted model's weights."""
    if licence is not None and licence.confirmation is not None:
        return
    named = terms(licence) if licence else None
    what = "no licence found" if named is None else f"under {named}"
    raise ModelValidationError(
        f"The converted model was not uploaded: confirm you may use its weights "
        f"({what}) in a data owner's secure environment by passing "
        f"licence_confirmed=True. See {report}."
    )
