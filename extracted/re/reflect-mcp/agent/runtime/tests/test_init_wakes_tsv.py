"""
Test: wakes.tsv header written by `reflect init` matches the 14-column
format that wake.py rows emit.

Regression guard for the missing `track` column bug (init.py
_WAKES_TSV_HEADER was 8 columns; wake.py rows were 9), the subsequent
`model` column addition (now 10 columns), the S-BMK4 version stamp
columns (reflect_commit, reflect_version_tag, wake_md_git_sha — now 13),
and the S-BMK5 `track` column appended at position 14 (now 14).
"""

import tempfile
from pathlib import Path

from agent.cli.ops.init import init_project
from agent.runtime.wake import WAKES_TSV_HEADER as RUNTIME_HEADER


def test_init_wakes_tsv_header_matches_runtime():
    """wakes.tsv written by init_project has the same header as wake.py."""
    with tempfile.TemporaryDirectory() as tmp:
        result = init_project("demo", Path(tmp))
        assert result["ok"], f"init_project failed: {result['message']}"

        tsv = Path(result["project_dir"]) / "agent" / "runtime" / "wakes.tsv"
        assert tsv.exists(), "wakes.tsv not created by init_project"

        header = tsv.read_text()
        assert header == RUNTIME_HEADER, (
            f"init wakes.tsv header does not match runtime header.\n"
            f"  init:    {header!r}\n"
            f"  runtime: {RUNTIME_HEADER!r}"
        )


def test_init_wakes_tsv_header_has_track_column():
    """wakes.tsv header written by init_project includes 'track' as column 2."""
    with tempfile.TemporaryDirectory() as tmp:
        result = init_project("demo", Path(tmp))
        assert result["ok"], f"init_project failed: {result['message']}"

        tsv = Path(result["project_dir"]) / "agent" / "runtime" / "wakes.tsv"
        columns = tsv.read_text().rstrip("\n").split("\t")

        # S-BMK4 added 3 version columns (reflect_commit, reflect_version_tag,
        # wake_md_git_sha) bringing total to 13; S-BMK5 appended `track`
        # as column 14.
        assert len(columns) == 14, (
            f"expected 14 columns in wakes.tsv header, got {len(columns)}: {columns}"
        )
        assert columns[1] == "track", (
            f"expected column 2 to be 'track', got {columns[1]!r}"
        )


def test_init_wakes_tsv_header_has_model_column():
    """wakes.tsv header includes 'model' as column 10 (index 9)."""
    with tempfile.TemporaryDirectory() as tmp:
        result = init_project("demo", Path(tmp))
        assert result["ok"], f"init_project failed: {result['message']}"

        tsv = Path(result["project_dir"]) / "agent" / "runtime" / "wakes.tsv"
        columns = tsv.read_text().rstrip("\n").split("\t")

        # model is at index 9 (column 10); S-BMK4 added 3 more after it.
        assert "model" in columns, (
            f"'model' column not found in header: {columns}"
        )
        assert columns[9] == "model", (
            f"expected column 10 (index 9) to be 'model', got {columns[9]!r}: {columns}"
        )


def test_init_wakes_tsv_header_has_version_stamp_columns():
    """wakes.tsv header includes the S-BMK4 version stamp columns at positions 11-13."""
    with tempfile.TemporaryDirectory() as tmp:
        result = init_project("demo", Path(tmp))
        assert result["ok"], f"init_project failed: {result['message']}"

        tsv = Path(result["project_dir"]) / "agent" / "runtime" / "wakes.tsv"
        columns = tsv.read_text().rstrip("\n").split("\t")

        for col in ("reflect_commit", "reflect_version_tag", "wake_md_git_sha"):
            assert col in columns, (
                f"S-BMK4 column {col!r} missing from wakes.tsv header: {columns}"
            )
