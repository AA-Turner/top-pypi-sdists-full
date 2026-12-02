"""Ties adopter-facing doc version literals to the release-policy `latest`.

F7/F8 shipped stale copy-paste versions in `README.md` and
`docs/flywheel-skeleton-materializer.md`: the literals were hand-maintained, so
they drifted from the release the docs claimed to describe. Release prep now
stamps both docs (`prepare_flywheel_release`), and these tests are the other half
of the durable fix — CI fails, naming doc path, literal and policy value,
whenever a live self-reference literal disagrees with the **packaged** policy copy
(`src/methodology_framework/release_policy/release-policy.json`), the same copy
the version guard ships to adopters.

Unlike `test_contract_smoke_pin_policy_tie.py`, which pins the smoke legs to the
policy *floor* (`minimum_supported`), adopter-facing docs track `latest`.

`test_every_doc_version_token_is_classified` is the over-match guard: every
version-shaped token in either doc must be either a stamped self-reference or a
known historical mention (the v0.2.0 schema notes, `v0.5.1 CTWR smoke findings`).
"""

from __future__ import annotations

import json
from pathlib import Path

from methodology_framework import prepare_flywheel_release
from methodology_framework.doc_version_literals import (
    CANDIDATE_VERSION_RE,
    DOC_LITERAL_PATTERNS,
    HISTORICAL_LITERAL_SNIPPETS,
    MATERIALIZER_DOC_FILE,
    README_FILE,
    STAMPED_DOC_FILES,
    DocVersionLiteral,
    find_doc_version_literals,
    stamp_doc_versions,
)
from methodology_framework.flywheel_workflow_refs import load_packaged_release_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT_POLICY = REPO_ROOT / ".flywheel" / "release-policy.json"
PACKAGED_POLICY = (
    REPO_ROOT / "src" / "methodology_framework" / "release_policy" / "release-policy.json"
)


def _doc_text(doc_file: Path) -> str:
    return (REPO_ROOT / doc_file).read_text(encoding="utf-8")


def _literals(doc_file: Path, text: str | None = None) -> tuple[DocVersionLiteral, ...]:
    return find_doc_version_literals(text if text is not None else _doc_text(doc_file), doc_file)


def doc_literal_divergences(doc_file: Path, latest: str, text: str | None = None) -> list[str]:
    """Return one message per literal in ``doc_file`` disagreeing with ``latest``.

    Each message names the doc path, the offending literal, its line and pattern,
    and the policy value, so a CI failure is actionable without opening a file.
    """
    return [
        f"{doc_file.as_posix()}:{literal.line_number} carries {literal.pattern_name} "
        f"literal '{literal.literal}' but release-policy.json latest is {latest}"
        for literal in _literals(doc_file, text)
        if literal.version_ref != latest
    ]


def test_packaged_and_repo_root_policies_declare_the_same_latest() -> None:
    packaged = json.loads(PACKAGED_POLICY.read_text(encoding="utf-8"))
    repo_root = json.loads(REPO_ROOT_POLICY.read_text(encoding="utf-8"))
    assert packaged["latest"] == repo_root["latest"]
    assert load_packaged_release_policy().latest == packaged["latest"]


def test_doc_literals_equal_the_packaged_policy_latest() -> None:
    latest = load_packaged_release_policy().latest
    divergences = [
        message
        for doc_file in STAMPED_DOC_FILES
        for message in doc_literal_divergences(doc_file, latest)
    ]
    assert not divergences, "\n".join(divergences)


def test_both_adopter_facing_docs_carry_matched_literals() -> None:
    """A doc silently losing all matches would make the tie vacuously pass."""
    for doc_file in STAMPED_DOC_FILES:
        assert _literals(doc_file), f"no self-reference literal found in {doc_file.as_posix()}"


# One sample per pattern family, in the exact shape the docs (or an adopter
# snippet copied into them) use, so no pattern can rot into a no-op regex.
PATTERN_SAMPLES: dict[str, str] = {
    "reusable_workflow_ref": "uses: invoice-cloud/Flywheel/.github/workflows/sync.yml@v0.1.2",
    "composite_action_ref": (
        "uses: invoice-cloud/Flywheel/.github/actions/materialize-flywheel-skeleton@v0.1.2"
    ),
    "package_pin": 'pip install "FlywheelIC==0.1.2"',
    "backticked_tag_ref": "The `@v0.1.2` reusable workflows install from PyPI.",
    "action_input_flywheel_version": "    flywheel-version: v0.1.2",
    "action_input_flywheel_package_version": '    flywheel-package-version: "0.1.2"',
    "action_input_table_flywheel_version": (
        "| `flywheel-version` | **yes** | | Release ref (e.g. `v0.1.2`). |"
    ),
    "action_input_table_flywheel_package_version": (
        "| `flywheel-package-version` | **yes** | | Package version (e.g. `0.1.2`). |"
    ),
    "workflow_input_table_default": (
        "| `flywheel_version` | No | `0.1.2` | Advanced override for the PyPI package. |"
    ),
    "workflow_input_example": '      flywheel_version: "0.1.2"',
    "materializer_pr_title_example": 'pr-title: "chore: update Flywheel skeleton to v0.1.2"',
    "materializer_pr_body_example": (
        'pr-body: "Automated skeleton materialization for Flywheel v0.1.2."'
    ),
}


def test_every_pattern_family_matches_and_stamps_its_documented_shape() -> None:
    assert set(PATTERN_SAMPLES) == {pattern.name for pattern in DOC_LITERAL_PATTERNS}
    for name, sample in PATTERN_SAMPLES.items():
        literals = find_doc_version_literals(sample, README_FILE)
        assert [literal.pattern_name for literal in literals] == [name], sample
        stamped = stamp_doc_versions(sample, "v9.9.9")
        assert stamped == sample.replace("v0.1.2", "v9.9.9").replace("0.1.2", "9.9.9")


def test_matched_pattern_families_are_all_declared() -> None:
    """Live docs may not exercise every family, but every match must be a known one."""
    matched = {
        literal.pattern_name for doc_file in STAMPED_DOC_FILES for literal in _literals(doc_file)
    }
    assert matched <= set(PATTERN_SAMPLES)
    assert len(matched) >= len(PATTERN_SAMPLES) - 1


def test_every_doc_version_token_is_classified() -> None:
    """No version-shaped token may be neither stamped nor a known historical mention."""
    unclassified: list[str] = []
    for doc_file in STAMPED_DOC_FILES:
        text = _doc_text(doc_file)
        stamped = {
            offset
            for literal in _literals(doc_file, text)
            for offset in range(literal.start, literal.end)
        }
        historical = HISTORICAL_LITERAL_SNIPPETS.get(doc_file, ())
        for match in CANDIDATE_VERSION_RE.finditer(text):
            if match.start() in stamped:
                continue
            line_start = text.rfind("\n", 0, match.start()) + 1
            line_end = text.find("\n", match.end())
            line = text[line_start : line_end if line_end != -1 else len(text)]
            if any(snippet in line for snippet in historical):
                continue
            unclassified.append(
                f"{doc_file.as_posix()}:{text.count(chr(10), 0, match.start()) + 1} "
                f"has unclassified version token '{match.group()}' in: {line.strip()}"
            )
    assert not unclassified, (
        "Every version literal in an adopter-facing doc must be stamped at release or "
        "declared historical in HISTORICAL_LITERAL_SNIPPETS:\n" + "\n".join(unclassified)
    )


def test_stale_doc_literal_names_doc_literal_and_policy() -> None:
    """F7/F8's shape: a release moves the policy, a doc literal stays behind."""
    latest = load_packaged_release_policy().latest
    stale = _doc_text(README_FILE).replace(f"sync.yml@{latest}", "sync.yml@v0.9.1", 1)
    divergences = doc_literal_divergences(README_FILE, latest, stale)
    assert len(divergences) == 1
    assert "README.md" in divergences[0]
    assert "v0.9.1" in divergences[0]
    assert latest in divergences[0]


def test_policy_bump_without_restamping_docs_fails() -> None:
    """The reverse divergence: `latest` moves, the docs are never re-stamped."""
    current = load_packaged_release_policy().latest
    for doc_file in STAMPED_DOC_FILES:
        divergences = doc_literal_divergences(doc_file, "v9.9.9")
        assert divergences, f"a policy bump must flag {doc_file.as_posix()}"
        assert all(
            "v9.9.9" in message and current.removeprefix("v") in message for message in divergences
        )


def test_historical_materializer_mention_is_never_matched_or_stamped() -> None:
    """`v0.5.1 CTWR smoke findings` is the canary for an over-broad pattern."""
    text = _doc_text(MATERIALIZER_DOC_FILE)
    assert "(v0.5.1 CTWR smoke findings)" in text
    assert "v0.5.1" not in {literal.version_ref for literal in _literals(MATERIALIZER_DOC_FILE)}
    assert "(v0.5.1 CTWR smoke findings)" in stamp_doc_versions(text, "v9.9.9")


def test_historical_readme_mentions_survive_stamping() -> None:
    text = _doc_text(README_FILE)
    stamped = stamp_doc_versions(text, "v9.9.9")
    for snippet in HISTORICAL_LITERAL_SNIPPETS[README_FILE]:
        assert snippet in text, f"README no longer contains historical snippet: {snippet}"
        assert snippet in stamped, f"stamping rewrote historical snippet: {snippet}"


def test_readme_release_lifecycle_names_every_stamped_file() -> None:
    """Operator lore and the script must agree on the stamped-file set."""
    readme = _doc_text(README_FILE)
    lifecycle = readme.split("## Release lifecycle", 1)[1]
    for stamped_file in (
        prepare_flywheel_release.PYPROJECT_FILE,
        prepare_flywheel_release.VERSION_FILE,
        prepare_flywheel_release.TEMPLATE_VERSION_FILE,
        prepare_flywheel_release.RELEASE_POLICY_FILE,
        prepare_flywheel_release.PACKAGED_RELEASE_POLICY_FILE,
        prepare_flywheel_release.WRAPPER_TEMPLATE_DIR,
        *STAMPED_DOC_FILES,
    ):
        assert stamped_file.as_posix() in lifecycle, (
            f"README's release lifecycle does not name stamped path {stamped_file.as_posix()}"
        )


def test_stamping_the_live_docs_is_idempotent_at_latest() -> None:
    latest = load_packaged_release_policy().latest
    for doc_file in STAMPED_DOC_FILES:
        text = _doc_text(doc_file)
        assert stamp_doc_versions(text, latest) == text
