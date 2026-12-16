"""Tests for cmpnd.cli.pagination — the shared --limit/--offset helper."""

from __future__ import annotations

import argparse

import pytest

from cmpnd.cli import pagination
from cmpnd.cli.api_client import CliError


def _parser(*, with_page_aliases: bool, default_limit: int = 50) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cmpnd")
    pagination.add_args(p, with_page_aliases=with_page_aliases, default_limit=default_limit)
    return p


class TestLimitOffset:
    def test_passthrough(self):
        args = argparse.Namespace(limit=10, offset=20)
        assert pagination.wire(args, "limit_offset") == {"limit": 10, "offset": 20}

    def test_as_str(self):
        args = argparse.Namespace(limit=10, offset=20)
        assert pagination.wire(args, "limit_offset", as_str=True) == {"limit": "10", "offset": "20"}


class TestPageStyles:
    def test_page_size_offset_zero_is_page_one(self):
        args = argparse.Namespace(limit=50, offset=0)
        assert pagination.wire(args, "page_size") == {"page": 1, "page_size": 50}

    def test_page_size_offset_two_limits_is_page_three(self):
        args = argparse.Namespace(limit=50, offset=100)
        assert pagination.wire(args, "page_size") == {"page": 3, "page_size": 50}

    def test_per_page_key(self):
        args = argparse.Namespace(limit=25, offset=25)
        assert pagination.wire(args, "per_page") == {"page": 2, "per_page": 25}

    def test_per_page_as_str(self):
        args = argparse.Namespace(limit=25, offset=0)
        assert pagination.wire(args, "per_page", as_str=True) == {"page": "1", "per_page": "25"}

    def test_non_multiple_offset_errors_with_nearest(self):
        args = argparse.Namespace(limit=50, offset=1)
        with pytest.raises(CliError) as exc:
            pagination.wire(args, "page_size")
        msg = str(exc.value)
        assert "multiple of --limit" in msg
        assert "--offset 0 or 50" in msg

    def test_non_positive_limit_errors(self):
        args = argparse.Namespace(limit=0, offset=0)
        with pytest.raises(CliError):
            pagination.wire(args, "page_size")


class TestDeprecatedAliases:
    def test_per_page_translates_and_warns(self, capsys):
        parser = _parser(with_page_aliases=True)
        args = parser.parse_args(["--per-page", "10"])
        assert pagination.wire(args, "page_size") == {"page": 1, "page_size": 10}
        assert "deprecated" in capsys.readouterr().err

    def test_page_and_per_page_translate_and_warn(self, capsys):
        parser = _parser(with_page_aliases=True)
        args = parser.parse_args(["--page", "2", "--per-page", "10"])
        # page 2 at size 10 → offset 10 → page 2, page_size 10.
        assert pagination.wire(args, "page_size") == {"page": 2, "page_size": 10}
        assert "deprecated" in capsys.readouterr().err

    def test_page_alone_uses_resolved_limit_as_size(self, capsys):
        parser = _parser(with_page_aliases=True, default_limit=50)
        args = parser.parse_args(["--page", "3"])
        # No --per-page: size is the resolved --limit default (50). page 3 → offset 100.
        assert pagination.wire(args, "page_size") == {"page": 3, "page_size": 50}
        assert "deprecated" in capsys.readouterr().err

    def test_new_flags_do_not_warn(self, capsys):
        parser = _parser(with_page_aliases=True)
        args = parser.parse_args(["--limit", "5"])
        assert pagination.wire(args, "page_size") == {"page": 1, "page_size": 5}
        assert capsys.readouterr().err == ""


class TestAddArgs:
    def test_defaults(self):
        parser = _parser(with_page_aliases=True, default_limit=42)
        args = parser.parse_args([])
        assert args.limit == 42
        assert args.offset == 0
        assert args.page is None
        assert args.per_page is None

    def test_no_aliases_when_disabled(self):
        parser = _parser(with_page_aliases=False)
        args = parser.parse_args([])
        assert not hasattr(args, "page")
        assert not hasattr(args, "per_page")


def _cursor_parser(*, with_page_aliases: bool = True) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cmpnd")
    pagination.add_cursor_args(p, with_page_aliases=with_page_aliases, default_limit=50)
    return p


class TestCursorPaging:
    """A trace list pages by cursor; --offset and --page are its deprecated spellings."""

    def test_the_first_page_names_its_size_alone(self):
        assert pagination.cursor_wire(_cursor_parser().parse_args([])) == {"page_size": 50}

    def test_a_cursor_continues_after_the_page_before(self, capsys):
        args = _cursor_parser().parse_args(["--limit", "10", "--cursor", "2026-08-01T00:00:00Z~abc"])
        assert pagination.cursor_wire(args) == {"page_size": 10, "cursor": "2026-08-01T00:00:00Z~abc"}
        assert capsys.readouterr().err == ""

    @pytest.mark.parametrize(
        ("argv", "flag", "body"),
        [
            (["--offset", "100"], "--offset", {"page": 3, "page_size": 50}),
            (["--page", "2", "--per-page", "10"], "--page", {"page": 2, "page_size": 10}),
        ],
    )
    def test_a_row_number_warns_and_still_reads_its_page(self, capsys, argv, flag, body):
        args = _cursor_parser().parse_args(argv)
        assert pagination.cursor_wire(args) == body
        assert f"'{flag}' is deprecated; use '--cursor' instead." in capsys.readouterr().err

    @pytest.mark.parametrize("argv", [["--offset", "50"], ["--page", "2"]])
    def test_a_cursor_beside_a_row_number_is_refused(self, argv):
        args = _cursor_parser().parse_args(["--cursor", "c", *argv])
        with pytest.raises(CliError, match="--cursor"):
            pagination.cursor_wire(args)

    def test_a_query_route_names_its_page_size_in_its_own_style(self):
        args = _cursor_parser().parse_args(["--limit", "10", "--cursor", "c"])
        assert pagination.cursor_wire(args, size_field="per_page", as_str=True) == {"per_page": "10", "cursor": "c"}
        args = _cursor_parser().parse_args(["--limit", "10", "--offset", "20"])
        assert pagination.cursor_wire(args, size_field="per_page", as_str=True) == {"page": "3", "per_page": "10"}

    def test_help_marks_offset_deprecated(self):
        help_text = _cursor_parser(with_page_aliases=False).format_help()
        assert "--cursor" in help_text
        assert "deprecated; use --cursor" in help_text
