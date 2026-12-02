"""Tests for the recursive command-tree help."""

from __future__ import annotations

from cmpnd.cli import tree_help


def _nested_parser() -> tree_help.TreeHelpParser:
    parser = tree_help.TreeHelpParser(prog="cmpnd")
    sub = parser.add_subparsers()
    valsets = sub.add_parser("valsets", help="Manage validation sets")
    vsub = valsets.add_subparsers()
    vsub.add_parser("create", help="Create a valset")
    vsub.add_parser("list", help="List valsets")
    entries = vsub.add_parser("entries", help="Manage entries")
    esub = entries.add_subparsers()
    esub.add_parser("create", help="Add an entry")
    esub.add_parser("delete", help="Retire an entry")
    return parser


class TestCommandTree:
    def test_rows_are_full_copy_pasteable_paths(self):
        parser = _nested_parser()
        valsets_parser = parser._subparsers._group_actions[0].choices["valsets"]  # type: ignore[union-attr]
        tree = tree_help.format_command_tree(valsets_parser)
        lines = [line.strip() for line in tree.splitlines()]
        assert lines[0] == "commands:"
        # Each command carries its full path from the group down — pasteable as-is.
        assert any(line.startswith("valsets create ") for line in lines)
        assert any(line.startswith("valsets entries create ") for line in lines)
        assert any(line.startswith("valsets entries delete ") for line in lines)

    def test_no_glyph_decoration(self):
        parser = _nested_parser()
        valsets_parser = parser._subparsers._group_actions[0].choices["valsets"]  # type: ignore[union-attr]
        tree = tree_help.format_command_tree(valsets_parser)
        for glyph in ("├", "└", "│", "─"):
            assert glyph not in tree

    def test_depth_first_order_keeps_children_under_their_group(self):
        parser = _nested_parser()
        valsets_parser = parser._subparsers._group_actions[0].choices["valsets"]  # type: ignore[union-attr]
        paths = [line.strip().split("  ")[0] for line in tree_help.format_command_tree(valsets_parser).splitlines()[1:]]
        assert paths.index("valsets entries") < paths.index("valsets entries create")
        assert paths.index("valsets entries create") == paths.index("valsets entries") + 1


class TestTreeHelpParser:
    def test_help_reveals_nested_commands(self):
        parser = _nested_parser()
        valsets_parser = parser._subparsers._group_actions[0].choices["valsets"]  # type: ignore[union-attr]
        text = valsets_parser.format_help()
        assert "valsets entries create" in text  # the nested command argparse would hide

    def test_help_keeps_usage_command_placeholder(self):
        # Suppressing argparse's body listing must not drop the command from usage.
        parser = _nested_parser()
        valsets_parser = parser._subparsers._group_actions[0].choices["valsets"]  # type: ignore[union-attr]
        text = valsets_parser.format_help()
        usage_line = text.splitlines()[0]
        assert usage_line.startswith("usage:")
        assert "{create,list,entries}" in usage_line

    def test_format_help_does_not_mutate_parsing(self):
        # The action removed for rendering is restored, so parsing still works.
        parser = _nested_parser()
        valsets_parser = parser._subparsers._group_actions[0].choices["valsets"]  # type: ignore[union-attr]
        valsets_parser.format_help()
        ns = valsets_parser.parse_args(["create"])
        assert ns is not None
