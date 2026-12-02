"""Tests for Flywheel release artifact stamping."""

from __future__ import annotations

import json
import textwrap
import zipfile
from pathlib import Path
from typing import Any

import pytest

from methodology_framework import prepare_flywheel_release


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_deck(repo_root: Path, *slide_runs: tuple[str, ...]) -> None:
    """Write a minimal deck: one slide XML per entry, each a sequence of ``<a:t>`` runs."""
    deck_path = repo_root / prepare_flywheel_release.ONBOARDING_DECK_FILE
    deck_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(deck_path, "w") as deck:
        deck.writestr("[Content_Types].xml", "<Types/>")
        for index, runs in enumerate(slide_runs, start=1):
            body = "".join(f"<a:r><a:t>{run}</a:t></a:r>" for run in runs)
            deck.writestr(f"ppt/slides/slide{index}.xml", f"<p:sld><a:p>{body}</a:p></p:sld>")


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _release_policy(latest: str = "v0.4.13", minimum_supported: str = "v0.4.11") -> str:
    # The floor deliberately differs from `latest` so any test through this
    # fixture would catch the stamper moving it (2026-08-19 regression).
    return (
        "{\n"
        f'  "latest": "{latest}",\n'
        f'  "minimum_supported": "{minimum_supported}",\n'
        '  "max_minor_lag": 3,\n'
        '  "blocked_versions": [],\n'
        '  "warning_versions": []\n'
        "}\n"
    )


def _wrapper(workflow_name: str, ref: str = "v0.4.13", package_version: str = "0.4.13") -> str:
    return textwrap.dedent(
        f"""\
        jobs:
          call-flywheel:
            uses: invoice-cloud/Flywheel/.github/workflows/{workflow_name}@{ref}
            with:
              install_from_local: false
              flywheel_version: "{package_version}"
        """
    )


def _readme(ref: str = "v0.4.13", package_version: str = "0.4.13") -> str:
    return textwrap.dedent(
        f"""\
        # Flywheel

        ```yaml
        uses: invoice-cloud/Flywheel/.github/workflows/sync.yml@{ref}
        ```

        The `@{ref}` reusable workflows install `FlywheelIC=={package_version}` from PyPI.

        | Input | Required | Default | Description |
        |-------|----------|---------|-------------|
        | `flywheel_version` | No | `{package_version}` | Advanced override. |

        > **v0.2.0 breaking change:** `--apply` was removed.
        """
    )


def _materializer_doc(ref: str = "v0.4.13", package_version: str = "0.4.13") -> str:
    return textwrap.dedent(
        f"""\
        # Flywheel Skeleton Materializer Action

        ```yaml
        - uses: invoice-cloud/Flywheel/.github/actions/materialize-flywheel-skeleton@{ref}
          with:
            flywheel-version: {ref}
            flywheel-package-version: "{package_version}"
            pr-title: "chore: update Flywheel skeleton to {ref}"
            pr-body: "Automated skeleton materialization for Flywheel {ref}."
        ```

        | Input | Required | Default | Description |
        |---|---|---|---|
        | `flywheel-version` | **yes** | | Release ref (e.g. `{ref}`). |
        | `flywheel-package-version` | **yes** | | Package version (e.g. `{package_version}`). |

        Three defect classes that previously shipped undetected
        (v0.5.1 CTWR smoke findings) are now checked.
        """
    )


def _consumer_materialize(ref: str = "v0.4.13") -> str:
    return textwrap.dedent(
        f"""\
        jobs:
          materialize:
            steps:
              - name: Materialize Flywheel skeleton
                uses: invoice-cloud/Flywheel/.github/actions/materialize-flywheel-skeleton@{ref}
                with:
                  flywheel-version: ${{{{ steps.ref.outputs.ref }}}}
        """
    )


def _write_release_fixture(repo_root: Path) -> None:
    _write(
        repo_root / "pyproject.toml",
        textwrap.dedent("""\
            [build-system]
            requires = ["setuptools>=70.0"]

            [project]
            name = "FlywheelIC"
            version = "0.4.13"
        """),
    )
    _write(repo_root / ".flywheel" / "version", "v0.4.13\n")
    _write(repo_root / ".flywheel" / "release-policy.json", _release_policy())
    _write(
        repo_root / "src" / "methodology_framework" / "release_policy" / "release-policy.json",
        _release_policy(),
    )
    _write(
        repo_root / "src" / "methodology_framework" / "templates" / ".flywheel" / "version",
        "v0.4.13\n",
    )
    wrapper_root = (
        repo_root / "src" / "methodology_framework" / "templates" / "github_workflows" / "wrappers"
    )
    _write(wrapper_root / "flywheel-sync.yml", _wrapper("sync.yml"))
    _write(wrapper_root / "flywheel-populate-story-acus.yml", _wrapper("populate-story-acus.yml"))
    _write(
        wrapper_root / "flywheel-build-and-register.yml",
        _wrapper("build-and-register.yml"),
    )
    _write(
        repo_root / prepare_flywheel_release.CONSUMER_MATERIALIZE_TEMPLATE,
        _consumer_materialize(),
    )
    _write(repo_root / "README.md", _readme())
    _write(repo_root / "docs" / "flywheel-skeleton-materializer.md", _materializer_doc())
    _write_deck(repo_root, ("Welcome",), ("What&apos;s New in v0.4.", "15"))


def test_prepare_release_stamps_all_release_artifacts(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)

    result = prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")

    assert result.version_ref == "v0.4.15"
    assert result.package_version == "0.4.15"
    assert (tmp_path / "pyproject.toml").read_text(encoding="utf-8").count(
        'version = "0.4.15"'
    ) == 1
    assert (tmp_path / ".flywheel" / "version").read_text(encoding="utf-8") == "v0.4.15\n"
    assert (
        tmp_path / "src" / "methodology_framework" / "templates" / ".flywheel" / "version"
    ).read_text(encoding="utf-8") == "v0.4.15\n"

    repo_policy = json.loads(
        (tmp_path / ".flywheel" / "release-policy.json").read_text(encoding="utf-8")
    )
    packaged_policy = json.loads(
        (
            tmp_path / "src" / "methodology_framework" / "release_policy" / "release-policy.json"
        ).read_text(encoding="utf-8")
    )
    assert repo_policy == packaged_policy
    assert repo_policy["latest"] == "v0.4.15"
    # Floor preserved, never stamped — floor moves are stories, not release mechanics.
    assert repo_policy["minimum_supported"] == "v0.4.11"

    wrapper_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (
            tmp_path
            / "src"
            / "methodology_framework"
            / "templates"
            / "github_workflows"
            / "wrappers"
        ).glob("flywheel-*.yml")
    )
    assert "@v0.4.15" in wrapper_text
    assert 'flywheel_version: "0.4.15"' in wrapper_text
    assert "v0.4.13" not in wrapper_text
    assert 'flywheel_version: "0.4.13"' not in wrapper_text
    assert result.changed_files

    readme_text = (tmp_path / "README.md").read_text(encoding="utf-8")
    materializer_text = (tmp_path / "docs" / "flywheel-skeleton-materializer.md").read_text(
        encoding="utf-8"
    )
    assert readme_text == _readme("v0.4.15", "0.4.15")
    assert materializer_text == _materializer_doc("v0.4.15", "0.4.15")
    assert Path("README.md") in result.changed_files
    assert Path("docs/flywheel-skeleton-materializer.md") in result.changed_files

    consumer_template = prepare_flywheel_release.CONSUMER_MATERIALIZE_TEMPLATE
    assert (tmp_path / consumer_template).read_text(encoding="utf-8") == (
        _consumer_materialize("v0.4.15")
    )
    assert consumer_template in result.changed_files
    # pyproject, two version files, two policies, three wrappers, consumer template, two docs.
    assert len(result.changed_files) == 11


def test_prepare_release_requires_the_consumer_materialize_template(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)
    (tmp_path / prepare_flywheel_release.CONSUMER_MATERIALIZE_TEMPLATE).unlink()

    with pytest.raises(FileNotFoundError, match="consumer materialize template"):
        prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")


def test_prepare_release_never_moves_the_policy_floor(tmp_path: Path) -> None:
    """Stamping must not touch ``minimum_supported`` — floor moves are stories.

    Regression for the 2026-08-19 v0.12.0 cut: the stamper set floor=latest,
    which under live policy resolution would have failed every not-yet-upgraded
    adopter's version guard the instant the wheel published. The METH-54 tie
    test caught it on the release branch; this pins the stamper directly.
    """
    _write_release_fixture(tmp_path)

    prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")

    for policy_path in (
        tmp_path / ".flywheel" / "release-policy.json",
        tmp_path / "src" / "methodology_framework" / "release_policy" / "release-policy.json",
    ):
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        assert policy["latest"] == "v0.4.15"
        assert policy["minimum_supported"] == "v0.4.11"


def test_prepare_release_keeps_historical_doc_versions(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)

    prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")

    readme_text = (tmp_path / "README.md").read_text(encoding="utf-8")
    materializer_text = (tmp_path / "docs" / "flywheel-skeleton-materializer.md").read_text(
        encoding="utf-8"
    )
    assert "**v0.2.0 breaking change:**" in readme_text
    assert "(v0.5.1 CTWR smoke findings)" in materializer_text


def test_prepare_release_writes_lf_regardless_of_platform(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_release_fixture(tmp_path)
    write_text_kwargs: list[tuple[Path, dict[str, object]]] = []
    original_write_text = Path.write_text

    def recording_write_text(self: Path, *args: Any, **kwargs: Any) -> int:
        write_text_kwargs.append((self, kwargs))
        return original_write_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", recording_write_text)
    result = prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")
    monkeypatch.undo()

    assert result.changed_files
    for relative_path in result.changed_files:
        data = (tmp_path / relative_path).read_bytes()
        assert b"\r\n" not in data, relative_path
        lf_content = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        assert len(data) == len(lf_content.encode("utf-8")), relative_path

    assert write_text_kwargs
    unpinned = [path for path, kwargs in write_text_kwargs if kwargs.get("newline") != "\n"]
    assert not unpinned, f'write_text called without newline="\\n" for: {unpinned}'


def test_prepare_release_fails_loudly_when_stamped_doc_is_missing(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)
    (tmp_path / "docs" / "flywheel-skeleton-materializer.md").unlink()

    with pytest.raises(FileNotFoundError, match="flywheel-skeleton-materializer.md"):
        prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")


def test_prepare_release_is_idempotent(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)

    first = prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")
    second = prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")

    assert first.changed_files
    assert second.changed_files == ()


def test_prepare_release_rejects_invalid_version(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)

    with pytest.raises(ValueError, match="Invalid Flywheel version ref"):
        prepare_flywheel_release.prepare_release(tmp_path, "0.4.15-rc.1")


def test_prepare_release_cli_prints_changed_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_release_fixture(tmp_path)

    assert (
        prepare_flywheel_release.main(["--repo-root", str(tmp_path), "--version", "0.4.15"]) == 0
    )

    captured = capsys.readouterr()
    assert "Prepared Flywheel release v0.4.15" in captured.out
    assert "pyproject.toml" in captured.out


def test_prepare_release_accepts_a_version_the_deck_names(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)
    _write_deck(tmp_path, ("Picking Up",), ("What's New in v9.9.0",))

    result = prepare_flywheel_release.prepare_release(tmp_path, "9.9.0")

    assert Path("pyproject.toml") in result.changed_files


def test_prepare_release_refuses_a_version_the_deck_does_not_name(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)
    _write_deck(tmp_path, ("Picking Up",), ("What's New in v9.9.0",))
    before = _tree_bytes(tmp_path)

    with pytest.raises(ValueError) as excinfo:
        prepare_flywheel_release.prepare_release(tmp_path, "9.9.1")

    assert str(excinfo.value) == (
        "onboarding deck does not name v9.9.1 — update docs 'What's New' and 'Picking Up' "
        "slides before preparing the release (rule: methodology/followups.md § "
        "'Retro 2026-10-20 follow-ups (first clean run)')"
    )
    assert _tree_bytes(tmp_path) == before


def test_prepare_release_requires_the_onboarding_deck(tmp_path: Path) -> None:
    _write_release_fixture(tmp_path)
    (tmp_path / prepare_flywheel_release.ONBOARDING_DECK_FILE).unlink()
    before = _tree_bytes(tmp_path)

    with pytest.raises(FileNotFoundError, match="onboarding deck"):
        prepare_flywheel_release.prepare_release(tmp_path, "0.4.15")

    assert _tree_bytes(tmp_path) == before


def test_in_repo_deck_names_a_version() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    texts = prepare_flywheel_release._deck_slide_texts(
        repo_root / prepare_flywheel_release.ONBOARDING_DECK_FILE
    )

    assert any("What's New in v" in text.replace("\u2019", "'") for text in texts)
