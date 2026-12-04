import importlib.util
import sys
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import click

_SPEC = importlib.util.spec_from_file_location(
    "readme_reference", Path(__file__).parent.parent / "docs" / "readme_reference.py"
)
assert _SPEC and _SPEC.loader
# docs/ isn't a package, so load the script by path. It must be in sys.modules before it runs,
# because dataclasses look their module up there.
readme_reference = importlib.util.module_from_spec(_SPEC)
sys.modules["readme_reference"] = readme_reference
_SPEC.loader.exec_module(readme_reference)


@click.group(help="Sample CLI.")
@click.option("--profile", help="Profile to use.")
def root(profile):
    pass


@root.group(help="Manage things.\n\nThings hold <values> and {braces}.")
def things():
    pass


@things.command(name="add", help="Add a thing.\n\n\b\nfirst line\n  indented line")
@click.argument("name")
@click.option("--kind", type=click.Choice(["a", "b"]), required=True, help="Kind of thing.")
@click.option("--size", default=3, show_default=True, help="Size of the thing.")
@click.option("--token", envvar="SAMPLE_TOKEN", help="Token, see `--token <value>`.")
@click.option("--secret", hidden=True, help="Hidden option.")
@click.option("--dry-run/--no-dry-run", default=False, help="Preview only.")
def add(name, kind, size, token, secret, dry_run):
    pass


@things.command(name="internal", hidden=True, help="Not for users.")
def internal():
    pass


@root.command(help="Check the setup.")
def validate():
    pass


class BuildPagesTest(TestCase):
    def setUp(self):
        self.files = readme_reference.build_pages(root, prog="sample")

    def test_layout(self):
        self.assertEqual(
            sorted(self.files),
            ["_order.yaml", "cli-v1-sample-things.md", "cli-v1-sample-validate.md", "index.md"],
        )
        self.assertEqual(
            self.files["_order.yaml"], "- cli-v1-sample-things\n- cli-v1-sample-validate\n"
        )

    def test_frontmatter_keeps_pages_visible_without_an_excerpt(self):
        # An excerpt would repeat the help text the page opens with, right under the title.
        for page in self.files.values():
            if page.startswith("---"):
                self.assertNotIn("excerpt:", page.split("---")[1])
        self.assertTrue(
            self.files["cli-v1-sample-things.md"].startswith(
                '---\ntitle: "sample things (CLI v1)"\nhidden: false\n---\n'
            )
        )

    def test_root_page_lists_commands(self):
        index = self.files["index.md"]
        # The page is the "v1" entry under CLI Reference, next to v2; its text names the Python CLI.
        self.assertTrue(index.startswith('---\ntitle: "v1"\n'))
        self.assertIn("v1 of the Monte Carlo CLI: the Python CLI", index)
        self.assertIn("https://clidocs.getmontecarlo.com/v2/", index)
        self.assertIn("- `--profile <profile>`: Profile to use.", index)
        # Plain link text, since ReadMe styles a code-span link as code rather than as a link.
        self.assertIn("- [sample things](doc:cli-v1-sample-things): Manage things.", index)
        self.assertIn("- [sample validate](doc:cli-v1-sample-validate): Check the setup.", index)

    def test_command_page(self):
        page = self.files["cli-v1-sample-things.md"]
        self.assertIn("Things hold &lt;values&gt; and &#123;braces&#125;.", page)
        self.assertIn("### `sample things add`", page)
        self.assertIn("```shell\nsample things add [OPTIONS] NAME\n```", page)
        self.assertIn("```text\nfirst line\n  indented line\n```", page)
        self.assertIn("- `--kind <kind>`: **Required** Kind of thing. Options: `a` | `b`.", page)
        self.assertIn("- `--size <size>`: Size of the thing. Default: `3`.", page)
        self.assertIn(
            "- `--token <token>`: Token, see `--token <value>`. "
            "Environment variable: `SAMPLE_TOKEN`.",
            page,
        )
        self.assertIn("- `--dry-run / --no-dry-run`: Preview only.", page)
        self.assertIn("- `NAME`: Required argument.", page)
        self.assertIn(
            "Source: [sample things add in the CLI reference]"
            "(https://clidocs.getmontecarlo.com/#sample-things-add)",
            page,
        )
        self.assertIn(readme_reference.GENERATED_NOTE, page)

    def test_hidden_commands_and_options_are_left_out(self):
        everything = "".join(self.files.values())
        self.assertNotIn("internal", everything)
        self.assertNotIn("--secret", everything)

    def test_home_folder_is_shown_as_tilde(self):
        @click.command(help=f"Reads {Path.home()}/.mcd by default.")
        def configure():
            pass

        group = click.Group(commands={"configure": configure})
        page = readme_reference.build_pages(group, prog="sample")["cli-v1-sample-configure.md"]
        self.assertIn("Reads ~/.mcd by default.", page)
        self.assertNotIn(str(Path.home()), page)

    def test_long_command_is_split_into_a_folder(self):
        with patch.object(readme_reference, "SPLIT_BYTES", 500):
            files = readme_reference.build_pages(root, prog="sample")
        self.assertIn("cli-v1-sample-things/index.md", files)
        self.assertIn("cli-v1-sample-things/cli-v1-sample-things-add.md", files)
        self.assertEqual(files["cli-v1-sample-things/_order.yaml"], "- cli-v1-sample-things-add\n")
        self.assertNotIn("cli-v1-sample-things.md", files)
        self.assertIn(
            "- [sample things add](doc:cli-v1-sample-things-add): Add a thing.",
            files["cli-v1-sample-things/index.md"],
        )
        self.assertIn(
            "`sample things add` is a command of v1 of the Monte Carlo CLI, the Python CLI "
            "(`montecarlodata`), in the `sample things` group.",
            files["cli-v1-sample-things/cli-v1-sample-things-add.md"],
        )

    def test_long_summary_is_cut_at_a_word(self):
        @click.command(help="word " * 100)
        def wordy():
            pass

        summary = readme_reference.summary(wordy)
        self.assertLessEqual(len(summary), readme_reference.SUMMARY_CHARS)
        self.assertTrue(summary.endswith("word..."))


class RealCliTest(TestCase):
    def test_pages_are_deterministic_and_well_formed(self):
        from montecarlodata.cli import entry_point

        files = readme_reference.build_pages(entry_point)
        self.assertEqual(files, readme_reference.build_pages(entry_point))
        self.assertIn("index.md", files)
        self.assertIn("_order.yaml", files)
        for rel, content in files.items():
            self.assertNotIn(str(Path.home()), content, rel)
            if rel.endswith(".md"):
                self.assertIn(readme_reference.GENERATED_NOTE, content, rel)
                self.assertTrue(content.startswith("---\ntitle: "), rel)


class AddToOrderTest(TestCase):
    def _order(self, tmp, text):
        path = Path(tmp) / "_order.yaml"
        path.write_text(text)
        return path

    def test_already_listed_is_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = "- a\n- cli-reference\n- b\n"
            path = self._order(tmp, text)
            self.assertFalse(readme_reference.add_to_order(path, "cli-reference", "a"))
            self.assertEqual(path.read_text(), text)

    def test_other_formatting_counts_as_listed(self):
        for entry in ["-  cli-reference  ", '- "cli-reference"', "- 'cli-reference'"]:
            with tempfile.TemporaryDirectory() as tmp:
                text = f"- a\n{entry}\n"
                path = self._order(tmp, text)
                self.assertFalse(readme_reference.add_to_order(path, "cli-reference", "a"))
                self.assertEqual(path.read_text(), text)

    def test_inserted_after_the_given_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._order(tmp, "- a\n- b\n- c\n")
            self.assertTrue(readme_reference.add_to_order(path, "new", "b"))
            self.assertEqual(path.read_text(), "- a\n- b\n- new\n- c\n")

    def test_appended_when_after_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._order(tmp, "- a\n- b")
            self.assertTrue(readme_reference.add_to_order(path, "new", "zzz"))
            self.assertEqual(path.read_text(), "- a\n- b\n- new\n")

    def test_appended_when_no_after_is_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._order(tmp, "- a\n")
            self.assertTrue(readme_reference.add_to_order(path, "new"))
            self.assertEqual(path.read_text(), "- a\n- new\n")

    def test_missing_file_exits(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                readme_reference.add_to_order(Path(tmp) / "_order.yaml", "new", "a")


class WritePagesTest(TestCase):
    def test_replaces_its_own_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cli-reference"
            files = readme_reference.build_pages(root, prog="sample")
            readme_reference.write_pages(files, out)
            (out / "cli-v1-sample-removed.md").write_text("stale")

            readme_reference.write_pages(files, out)

            self.assertFalse((out / "cli-v1-sample-removed.md").exists())
            self.assertTrue((out / "index.md").is_file())

    def test_refuses_a_folder_it_did_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "notes.md").write_text("keep me")

            with self.assertRaises(SystemExit):
                readme_reference.write_pages({"index.md": "new"}, out)

            self.assertEqual((out / "notes.md").read_text(), "keep me")
