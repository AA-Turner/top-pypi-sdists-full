"""Flywheel self-reference version literals in adopter-facing docs.

`README.md` and `docs/flywheel-skeleton-materializer.md` carry version literals an
adopter copy-pastes — reusable-workflow refs, the composite-action ref, the
`FlywheelIC==` pin, action-input example values, and the materializer's PR
title/body examples. Those literals must track the release policy's ``latest``
(unlike the contract smoke's pins, which deliberately track the *floor*).

Scoping is by **self-reference pattern**, never by a bare version regex:
historical mentions (the v0.2.0 schema notes, "v0.5.1 CTWR smoke findings", the
illustrative `pyproject.toml` bump) must survive stamping untouched. Every
pattern below therefore anchors on the surrounding self-reference syntax and
captures the version between a ``pre`` and a ``post`` group.

``HISTORICAL_LITERAL_SNIPPETS`` records the version-shaped tokens in those docs
that are deliberately *not* self-references, so a coverage test can prove the
pattern set matches 100% of the live literals.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

README_FILE = Path("README.md")
MATERIALIZER_DOC_FILE = Path("docs") / "flywheel-skeleton-materializer.md"
STAMPED_DOC_FILES: tuple[Path, ...] = (README_FILE, MATERIALIZER_DOC_FILE)

# A version-shaped token, with or without the ``v`` prefix. Only ever used
# *inside* a self-reference pattern, or as the candidate scanner for the
# coverage test — never as a stamping pattern on its own.
VERSION_TOKEN = r"v?\d+\.\d+\.\d+"
CANDIDATE_VERSION_RE = re.compile(VERSION_TOKEN)

_REF_VERSION = r"v\d+\.\d+\.\d+"
_PACKAGE_VERSION = r"\d+\.\d+\.\d+"


@dataclass(frozen=True)
class DocLiteralPattern:
    """A self-reference shape whose version literal is stamped at release."""

    name: str
    description: str
    regex: re.Pattern[str]


@dataclass(frozen=True)
class DocVersionLiteral:
    """One self-reference version literal found in a doc."""

    doc_file: Path
    pattern_name: str
    literal: str
    line_number: int
    start: int
    end: int

    @property
    def version_ref(self) -> str:
        """The literal normalized to a ``vX.Y.Z`` ref for comparison."""
        return self.literal if self.literal.startswith("v") else f"v{self.literal}"


def _pattern(
    name: str, description: str, pre: str, version: str, post: str = ""
) -> DocLiteralPattern:
    return DocLiteralPattern(
        name=name,
        description=description,
        regex=re.compile(f"(?P<pre>{pre})(?P<version>{version})(?P<post>{post})"),
    )


DOC_LITERAL_PATTERNS: tuple[DocLiteralPattern, ...] = (
    _pattern(
        "reusable_workflow_ref",
        "uses: invoice-cloud/Flywheel/.github/workflows/<name>.yml@vX.Y.Z",
        pre=r"invoice-cloud/Flywheel/\.github/workflows/[\w.-]+\.yml@",
        version=_REF_VERSION,
    ),
    _pattern(
        "composite_action_ref",
        "uses: invoice-cloud/Flywheel/.github/actions/<name>@vX.Y.Z",
        pre=r"invoice-cloud/Flywheel/\.github/actions/[\w.-]+@",
        version=_REF_VERSION,
    ),
    _pattern(
        "package_pin",
        "FlywheelIC==X.Y.Z",
        pre=r"FlywheelIC==",
        version=_PACKAGE_VERSION,
    ),
    _pattern(
        "backticked_tag_ref",
        "a backticked `@vX.Y.Z` release ref in prose",
        pre=r"`@",
        version=_REF_VERSION,
        post="`",
    ),
    _pattern(
        "action_input_flywheel_version",
        "materializer action input flywheel-version: vX.Y.Z",
        pre=r"flywheel-version:[ \t]*",
        version=_REF_VERSION,
    ),
    _pattern(
        "action_input_flywheel_package_version",
        'materializer action input flywheel-package-version: "X.Y.Z"',
        pre=r"flywheel-package-version:[ \t]*\"",
        version=_PACKAGE_VERSION,
        post='"',
    ),
    _pattern(
        "action_input_table_flywheel_version",
        "materializer input-table example for flywheel-version",
        pre=r"`flywheel-version`[^\n]*?\(e\.g\. `",
        version=_REF_VERSION,
        post=r"`\)",
    ),
    _pattern(
        "action_input_table_flywheel_package_version",
        "materializer input-table example for flywheel-package-version",
        pre=r"`flywheel-package-version`[^\n]*?\(e\.g\. `",
        version=_PACKAGE_VERSION,
        post=r"`\)",
    ),
    _pattern(
        "workflow_input_table_default",
        "README input-table default for the flywheel_version override",
        pre=r"`flywheel_version`[^|\n]*\|[^|\n]*\|[^|\n]*`",
        version=_PACKAGE_VERSION,
        post="`",
    ),
    _pattern(
        "workflow_input_example",
        'reusable-workflow input example flywheel_version: "X.Y.Z"',
        pre=r"flywheel_version:[ \t]*\"",
        version=_PACKAGE_VERSION,
        post='"',
    ),
    _pattern(
        "materializer_pr_title_example",
        "materializer PR-title example string",
        pre=r"update Flywheel skeleton to ",
        version=_REF_VERSION,
    ),
    _pattern(
        "materializer_pr_body_example",
        "materializer PR-body example string",
        pre=r"skeleton materialization for Flywheel ",
        version=_REF_VERSION,
    ),
)

# Version-shaped tokens in the stamped docs that are deliberately NOT
# self-references. Each entry is a substring of the line carrying the token; the
# coverage test uses them to prove the pattern set covers every live literal
# without over-matching history.
HISTORICAL_LITERAL_SNIPPETS: dict[Path, tuple[str, ...]] = {
    README_FILE: (
        # Historical CLI/schema notes — describe past releases, not the current one.
        "**v0.2.0 breaking change:**",
        "### JSON output schema (v0.2.0)",
        '"spec_version": "0.2.0"',
        "### Shape-def expansion (v0.1.2+)",
        # Illustrative release-flow example, deliberately not the live version.
        '(e.g. `"0.2.0"` → `"0.2.1"`)',
        "creates an annotated tag such as `v0.2.1`",
        # A methodology-requirements section number, not a version.
        "methodology requirements doc § 4.13.3",
    ),
    MATERIALIZER_DOC_FILE: (
        # The canary for over-broad regexes: a past incident reference.
        "(v0.5.1 CTWR smoke findings)",
    ),
}


def find_doc_version_literals(text: str, doc_file: Path) -> tuple[DocVersionLiteral, ...]:
    """Return every self-reference version literal in ``text``, in file order."""
    literals: list[DocVersionLiteral] = []
    for pattern in DOC_LITERAL_PATTERNS:
        for match in pattern.regex.finditer(text):
            start, end = match.span("version")
            literals.append(
                DocVersionLiteral(
                    doc_file=doc_file,
                    pattern_name=pattern.name,
                    literal=match.group("version"),
                    line_number=text.count("\n", 0, start) + 1,
                    start=start,
                    end=end,
                )
            )
    return tuple(sorted(literals, key=lambda literal: literal.start))


def stamp_doc_versions(text: str, version_ref: str) -> str:
    """Rewrite every self-reference version literal in ``text`` to ``version_ref``."""
    package_version = version_ref.removeprefix("v")

    def _replace(match: re.Match[str]) -> str:
        matched = match.group("version")
        replacement = version_ref if matched.startswith("v") else package_version
        return f"{match.group('pre')}{replacement}{match.group('post')}"

    for pattern in DOC_LITERAL_PATTERNS:
        text = pattern.regex.sub(_replace, text)
    return text
