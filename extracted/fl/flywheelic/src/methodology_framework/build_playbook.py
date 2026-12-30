#!/usr/bin/env python3
"""Build a concrete, project-bound playbook from the parameterized body + bindings.

Reads the parameterized playbook body from methodology/playbooks/router-base.body.md
and substitutes {{PLACEHOLDER}} tokens with the project-specific bindings defined in
.flywheel/playbook-bindings.yml.

The '## Variables required' section is preserved verbatim so placeholder
documentation remains legible in the rendered output.  The frontmatter
``version:`` value is injected as the ``{{VERSION}}`` binding automatically.

Usage:
    python -m methodology_framework.build_playbook \
        [--body PATH] [--bindings PATH] [--output PATH] [--check]

Options:
    --body PATH     Path to the parameterized playbook body (default: relative
                    to the current working directory).
    --bindings PATH Path to the YAML bindings file containing playbook_bindings:
                    (default: relative to the current working directory).
    --output PATH   Write the built playbook to PATH (default: stdout).
    --check         Validate only: exit 0 if no unreplaced tokens, exit 1 otherwise.
                    Does not write output.

When --body and --bindings are omitted, the script uses the required adopter
contract paths (methodology/playbooks/router-base.body.md and
.flywheel/playbook-bindings.yml) under the current working directory. This
matches adopter workflows, which run from the checked-out adopter repo root.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Literal, cast

import yaml

BODY_PATH = Path("methodology") / "playbooks" / "router-base.body.md"
CONFIG_PATH = Path(".flywheel") / "playbook-bindings.yml"

PLACEHOLDER_RE = re.compile(r"\{\{(\w+)\}\}")
VARS_SECTION_RE = re.compile(
    r"(^## Variables required$\n.*?)(?=^#{1,6}\s|\Z)",
    re.MULTILINE | re.DOTALL,
)
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_SUITE_LANE_RE = re.compile(
    r"[-A-Za-z0-9]+/(?!\.{1,2}/)[-A-Za-z0-9_.]+/\.github/workflows/[-A-Za-z0-9_.]+\.yml"
    r"@(?P<ref>[^\x00-\x20\x7f\s@~^:?*\[\\\"']+)"
)

TestStoryMode = Literal["off", "rules", "run"]


class BindingConfigError(ValueError):
    """Raised when the structured playbook bindings file is invalid."""


@dataclass(frozen=True)
class TestStoryConfig:
    mode: TestStoryMode
    test_folder: str | None = None
    runway_suite_lane: str | None = None


def load_bindings_config(config_text: str) -> dict[str, object]:
    """Parse a structured YAML bindings file into its top-level mapping.

    The file also carries top-level keys outside ``playbook_bindings`` (``REQ_REGISTRY``,
    the cost keys); readers of those keys share this loader.
    """
    try:
        loaded = yaml.safe_load(config_text)
    except yaml.YAMLError as exc:
        raise BindingConfigError(f"Invalid YAML bindings file: {exc}") from exc

    if not isinstance(loaded, dict):
        raise BindingConfigError("Invalid YAML bindings file: expected top-level mapping")
    return loaded


def extract_test_story_config(config_text: str) -> TestStoryConfig:
    """Read and validate adopter-owned test-story settings, not substitution tokens."""
    loaded = load_bindings_config(config_text)
    mode = loaded.get("TEST_STORY_MODE", "off")
    if not isinstance(mode, str) or mode not in ("off", "rules", "run"):
        raise BindingConfigError('TEST_STORY_MODE must be "off", "rules", or "run" (quote "off")')

    folder: str | None = None
    if "TEST_FOLDER" in loaded:
        raw_folder = loaded["TEST_FOLDER"]
        if (
            not isinstance(raw_folder, str)
            or not raw_folder.strip()
            or "\0" in raw_folder
            or PurePosixPath(raw_folder).is_absolute()
            or PureWindowsPath(raw_folder).anchor
            or ".." in PureWindowsPath(raw_folder).parts
        ):
            raise BindingConfigError("TEST_FOLDER must be a repo-relative directory path")
        folder = raw_folder
    elif mode != "off":
        raise BindingConfigError(f"TEST_FOLDER is required when TEST_STORY_MODE is {mode}")

    lane: str | None = None
    if "RUNWAY_SUITE_LANE" in loaded:
        raw_lane = loaded["RUNWAY_SUITE_LANE"]
        if (
            not isinstance(raw_lane, str)
            or (match := _SUITE_LANE_RE.fullmatch(raw_lane)) is None
            or not _valid_workflow_ref(match["ref"])
        ):
            raise BindingConfigError(
                "RUNWAY_SUITE_LANE must be one pinned workflow reference: "
                "owner/repo/.github/workflows/file.yml@ref"
            )
        lane = raw_lane
    elif mode == "run":
        raise BindingConfigError("RUNWAY_SUITE_LANE is required when TEST_STORY_MODE is run")

    return TestStoryConfig(cast(TestStoryMode, mode), folder, lane)


def _valid_workflow_ref(ref: str) -> bool:
    return (
        ".." not in ref
        and not ref.endswith(".")
        and all(
            part and not part.startswith(".") and not part.endswith(".lock")
            for part in ref.split("/")
        )
    )


def extract_bindings(config_text: str) -> dict[str, str]:
    """Extract playbook_bindings from a structured YAML bindings file."""
    loaded = load_bindings_config(config_text)

    if "playbook_bindings" not in loaded:
        raise BindingConfigError("Missing required top-level key: playbook_bindings")

    raw_bindings = loaded["playbook_bindings"]
    if not isinstance(raw_bindings, dict):
        raise BindingConfigError("playbook_bindings must be a mapping")

    bindings: dict[str, str] = {}
    for raw_key, raw_value in raw_bindings.items():
        if not isinstance(raw_key, str):
            raise BindingConfigError("playbook_bindings keys must be strings.")
        if not isinstance(raw_value, str):
            raise BindingConfigError(f"playbook_bindings.{raw_key} must be a string.")
        bindings[raw_key] = raw_value
    return bindings


def extract_version(body: str) -> str:
    """Extract the ``version:`` value from the body's YAML frontmatter."""
    fm_match = FRONTMATTER_RE.match(body)
    if not fm_match:
        return ""
    for line in fm_match.group(1).splitlines():
        stripped = line.strip()
        if stripped.startswith("version:"):
            return stripped.split(":", 1)[1].strip().strip('"').strip("'")
    return ""


def substitute(body: str, bindings: dict[str, str]) -> str:
    """Replace all {{PLACEHOLDER}} tokens with their bound values.

    The ``## Variables required`` section is excluded from substitution so
    that the placeholder-documentation table remains legible in the rendered
    output.
    """

    def replacer(m: re.Match[str]) -> str:
        key = m.group(1)
        if key in bindings:
            return bindings[key]
        return m.group(0)

    preserved_sections: list[tuple[int, int, str]] = []
    for sec_match in VARS_SECTION_RE.finditer(body):
        preserved_sections.append((sec_match.start(), sec_match.end(), sec_match.group(0)))

    if not preserved_sections:
        return PLACEHOLDER_RE.sub(replacer, body)

    parts: list[str] = []
    prev_end = 0
    for start, end, original in preserved_sections:
        parts.append(PLACEHOLDER_RE.sub(replacer, body[prev_end:start]))
        parts.append(original)
        prev_end = end
    parts.append(PLACEHOLDER_RE.sub(replacer, body[prev_end:]))
    return "".join(parts)


def find_unreplaced(text: str) -> list[str]:
    """Return a list of any remaining {{PLACEHOLDER}} tokens.

    Tokens inside the preserved ``## Variables required`` section are
    expected and excluded from the check.
    """
    stripped = VARS_SECTION_RE.sub("", text)
    return PLACEHOLDER_RE.findall(stripped)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--body",
        type=str,
        default=None,
        help="Path to the parameterized playbook body (default: auto-detected)",
    )
    parser.add_argument(
        "--bindings",
        type=str,
        default=None,
        help="Path to YAML bindings file with top-level playbook_bindings:",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Write built playbook to this path (default: stdout)",
    )
    parser.add_argument(
        "--check", action="store_true", help="Validate only; exit 1 if unreplaced tokens remain"
    )
    args = parser.parse_args()

    body_path = Path(args.body) if args.body else BODY_PATH
    config_path = Path(args.bindings) if args.bindings else CONFIG_PATH

    if not body_path.exists():
        print(f"ERROR: Body file not found: {body_path}", file=sys.stderr)
        return 1

    if not config_path.exists():
        print(f"ERROR: Config/bindings file not found: {config_path}", file=sys.stderr)
        return 1

    body = body_path.read_text()
    config = config_path.read_text()

    try:
        bindings = extract_bindings(config)
    except BindingConfigError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not bindings:
        print("ERROR: No playbook_bindings found in bindings file.", file=sys.stderr)
        return 1

    version = extract_version(body)
    if version:
        bindings["VERSION"] = version
        print(f"Version from frontmatter: {version}", file=sys.stderr)
    else:
        print("WARNING: No version found in body frontmatter.", file=sys.stderr)

    print(f"Bindings loaded: {bindings}", file=sys.stderr)

    result = substitute(body, bindings)

    unreplaced = find_unreplaced(result)
    if unreplaced:
        print(f"ERROR: Unreplaced tokens: {unreplaced}", file=sys.stderr)
        return 1

    if args.check:
        print("OK: All tokens substituted.", file=sys.stderr)
        return 0

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8", newline="\n")
        print(f"Built playbook written to: {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(result)

    return 0


if __name__ == "__main__":
    sys.exit(main())
