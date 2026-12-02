"""CLI ↔ REPL parity tests.

Closes the drift gap Drew flagged on PR #149: ``cmpnd <verb>`` (argparse)
and the bare ``cmpnd`` REPL share a handler set, but until now nothing
*enforced* that every CLI verb had a shell binding and vice versa. The
:mod:`cmpnd.cli.verbs` module makes that contract declarative; this test
file makes it executable.

The four checks below enumerate the actual wired surfaces — argparse
subparsers, the REPL globals dict, and the entity class — and assert
each is consistent with :data:`cmpnd.cli.verbs.VERBS`. If a future PR
adds ``cmpnd foo`` without a Verb entry (or vice versa), CI fails here.
"""

from __future__ import annotations

import argparse
import itertools
import re
from pathlib import Path
from unittest import mock

from cmpnd.cli import shell, verbs
from cmpnd.cli.api_client import ApiClient
from cmpnd.cli.commands import (
    admin as _admin,
)
from cmpnd.cli.commands import (
    assessments as _assessments,
)
from cmpnd.cli.commands import (
    auth as _auth,
)
from cmpnd.cli.commands import (
    datasets as _datasets,
)
from cmpnd.cli.commands import (
    deployments as _deployments,
)
from cmpnd.cli.commands import (
    evals as _evals,
)
from cmpnd.cli.commands import (
    optimizations as _optimizations,
)
from cmpnd.cli.commands import (
    org as _org,
)
from cmpnd.cli.commands import (
    programs as _programs,
)
from cmpnd.cli.commands import (
    provider_credentials as _credentials,
)
from cmpnd.cli.commands import (
    providers as _providers,
)
from cmpnd.cli.commands import (
    skill as _skill,
)
from cmpnd.cli.commands import (
    tool_servers as _tool_servers,
)
from cmpnd.cli.commands import (
    top as _top,
)
from cmpnd.cli.commands import (
    traces as _traces,
)
from cmpnd.cli.commands import (
    valsets as _valsets,
)

#: Every module registering a resource-tier noun group. `login` is excluded
#: deliberately: `login` / `logout` are task-tier top-level commands with no
#: noun, and `top` is the task tier itself.
_RESOURCE_MODULES = (
    _auth,
    _org,
    _providers,
    _credentials,
    _tool_servers,
    _admin,
    _optimizations,
    _programs,
    _traces,
    _evals,
    _datasets,
    _deployments,
    _assessments,
    _valsets,
    _skill,
)


def _argparse_subcommands() -> set[str]:
    """Return the set of `cmpnd <name>` subcommands wired by top.register()."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers()
    _top.register(subparsers)
    # add_subparsers exposes the choices map; keys are the wired verb names.
    return set(subparsers.choices.keys())


def _resource_leaves() -> list[tuple[str, ...]]:
    """Every resource-tier command path, as a tuple of its words.

    ``("traces", "list")``, ``("admin", "user", "show")`` — one entry per leaf
    parser, found by walking the real argparse tree rather than by reading the
    source, so a command registered any other way still has to answer to the
    vocabulary.
    """
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers()
    for module in _RESOURCE_MODULES:
        module.register(subparsers)

    leaves: list[tuple[str, ...]] = []

    def walk(choices: dict[str, argparse.ArgumentParser], path: tuple[str, ...]) -> None:
        for name, sub in choices.items():
            nested = [a for a in sub._actions if isinstance(a, argparse._SubParsersAction)]
            if nested:
                for action in nested:
                    walk(action.choices, path + (name,))
            else:
                leaves.append(path + (name,))

    walk(subparsers.choices, ())
    return leaves


def _shell_namespace() -> dict[str, object]:
    """Build a REPL namespace the way `launch()` does, without spinning a REPL."""
    client = ApiClient("k", "https://example.test")
    with mock.patch.object(shell, "_launch_repl"):
        return shell._make_namespace(client, "https://example.test")


class TestVerbRegistryShape:
    """Sanity: VERBS itself is well-formed."""

    def test_no_duplicate_names(self):
        names = [v.name for v in verbs.all_verbs()]
        assert len(names) == len(set(names)), f"duplicate verb names: {names}"

    def test_entity_verbs_declare_entity(self):
        for v in verbs.all_verbs():
            if v.shell_kind == "entity":
                assert v.shell_entity, f"verb {v.name} is entity-bound but shell_entity is unset"


class TestCliMatchesVerbs:
    """Every CLI subparser wired by top.register() has a VERBS entry."""

    def test_every_argparse_subcommand_is_in_verbs(self):
        wired = _argparse_subcommands()
        declared = {v.name for v in verbs.all_verbs()}
        extra = wired - declared
        assert not extra, (
            f"CLI subparsers without a Verb entry: {sorted(extra)}. "
            f"Add them to cmpnd/cli/verbs.py or remove from top.register()."
        )

    def test_every_verb_has_an_argparse_subcommand(self):
        wired = _argparse_subcommands()
        declared = {v.name for v in verbs.all_verbs()}
        missing = declared - wired
        assert not missing, (
            f"Verbs not registered as CLI subparsers: {sorted(missing)}. Add the add_parser call in top.register()."
        )

    def test_argparse_handler_matches_verb_handler(self):
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers()
        _top.register(subparsers)
        for name, subparser in subparsers.choices.items():
            # The handler is attached via set_defaults(func=...) and accessible
            # on the subparser's _defaults dict.
            wired_handler = subparser._defaults.get("func")
            declared_handler = verbs.by_name(name).handler
            assert wired_handler is declared_handler, (
                f"CLI verb {name!r} is wired to {wired_handler!r} but VERBS declares "
                f"{declared_handler!r}. The handler bound to add_parser must come from "
                f"cmpnd.cli.verbs (use the _handler helper in top.register)."
            )


class TestShellMatchesVerbs:
    """Every shell-side binding declared in VERBS shows up in the actual REPL surface."""

    def test_top_level_verbs_are_in_namespace(self):
        ns = _shell_namespace()
        for v in verbs.top_level():
            assert v.method in ns, (
                f"Verb {v.name!r} is shell_kind='top_level' but {v.method!r} "
                f"is not in the REPL namespace. Add it in shell._make_namespace."
            )
            assert callable(ns[v.method]), f"{v.method!r} in REPL namespace is not callable"

    def test_entity_verbs_are_methods_on_entity(self):
        # The @assert_entity_methods decorator on Deployment already guards
        # this at import time; re-asserting here keeps the failure mode
        # surfaced as a test rather than only as an ImportError, and it
        # catches anyone who removes the decorator.
        for v in verbs.for_entity("Deployment"):
            method = getattr(shell.Deployment, v.method, None)
            assert callable(method), (
                f"Verb {v.name!r} is bound to Deployment.{v.method} but the method is missing. "
                f"Add it to Deployment or update VERBS."
            )


class TestShortcuts:
    """A top-level command that repeats a namespaced one names it in its help.

    `cmpnd -h` lists the top-level commands beside the namespaced groups, so a
    reader cannot tell `ps` from a separate feature unless its help says which
    command it repeats. `Verb.shortcut_for` holds that command, and these
    checks hold the declaration, the CLI tree and the help text together.
    """

    def _wired_help(self) -> dict[str, str]:
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers()
        _top.register(subparsers)
        return {action.dest: action.help or "" for action in subparsers._choices_actions}

    def test_the_shortcuts_are_ps_run_and_inspect(self):
        declared = {v.name: v.shortcut_for for v in verbs.all_verbs() if v.shortcut_for}
        assert declared == {"ps": "deployments list", "run": "deployments run", "inspect": "deployments show"}

    def test_each_shortcut_names_a_namespaced_command(self):
        leaves = set(_resource_leaves())
        for v in verbs.all_verbs():
            if v.shortcut_for:
                assert tuple(v.shortcut_for.split()) in leaves, (
                    f"{v.name} names `cmpnd {v.shortcut_for}`, which is not a command"
                )

    def test_a_shortcuts_help_names_its_command(self):
        helps = self._wired_help()
        for v in verbs.all_verbs():
            if v.shortcut_for:
                assert helps[v.name].startswith(f"Shortcut for `cmpnd {v.shortcut_for}`"), helps[v.name]
            else:
                assert "Shortcut" not in helps[v.name], helps[v.name]


class TestOutputRule:
    """A namespaced read prints JSON by default, and a human view is opt-in.

    `cmpnd traces show` set this rule when it gained `--tree` and `--timeline` and kept
    its JSON default. A read that renders text by default and takes `--json` breaks
    it. An action command may still print a short result and take `--json`.
    """

    def _reads(self) -> dict[tuple[str, ...], argparse.ArgumentParser]:
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers()
        for module in _RESOURCE_MODULES:
            module.register(subparsers)
        reads: dict[tuple[str, ...], argparse.ArgumentParser] = {}

        def walk(choices: dict[str, argparse.ArgumentParser], path: tuple[str, ...]) -> None:
            for name, sub in choices.items():
                nested = [a for a in sub._actions if isinstance(a, argparse._SubParsersAction)]
                if nested:
                    for action in nested:
                        walk(action.choices, path + (name,))
                elif name in ("list", "show") or name in verbs.RELATION_NOUNS:
                    reads[path + (name,)] = sub

        walk(subparsers.choices, ())
        return reads

    def test_no_namespaced_read_offers_json(self):
        offenders = [
            " ".join(path)
            for path, sub in self._reads().items()
            if any("--json" in a.option_strings and a.help != argparse.SUPPRESS for a in sub._actions)
        ]
        assert not offenders, f"these reads render text by default and offer --json: {offenders}"

    def test_the_rule_reaches_the_reads_that_used_to_render(self):
        reads = self._reads()
        for path in (
            ("tool-servers", "list"),
            ("tool-servers", "show"),
            ("credentials", "list"),
            ("providers", "list"),
        ):
            assert path in reads
            assert any("--text" in a.option_strings for a in reads[path]._actions), path


class TestOptimizeBinding:
    """`optimize` is a dual-bound verb and both bindings are unconditional. It was
    hidden behind an env flag while the hosted path was reworked; the two bindings
    were revealed as one, so this pins that they are still present as one — a
    partial revival (CLI but not REPL) is the failure worth catching."""

    def test_optimize_is_bound_on_both_surfaces(self):
        assert "optimize" in _argparse_subcommands()
        assert "optimize" in _shell_namespace()


class TestResourceVocabulary:
    """Every resource-tier leaf answers to the vocabulary in `cli/verbs.py`.

    The task tier has had a declarative contract since VERBS; the resource tier
    had none, and four spellings of "read one" plus four of "remove" reached
    main because nothing ever asked a new command to justify its name. These
    checks make the vocabulary executable: a leaf outside every table fails
    here, and the fix is either to use a core verb or to add the name next to
    its reason — which is the point, since that is what a reviewer then sees.
    """

    def test_every_leaf_is_declared(self):
        undeclared = [path for path in _resource_leaves() if verbs.classify_path(path) == "undeclared"]
        assert not undeclared, (
            "Resource-tier commands whose name is in no vocabulary table:\n"
            + "\n".join(f"  cmpnd {' '.join(p)}" for p in sorted(undeclared))
            + f"\nUse one of {sorted(verbs.CORE_VERBS)}, or declare the name in "
            "cmpnd/cli/verbs.py (DOMAIN_VERBS with the reason it earns its own "
            "word, or RELATION_NOUNS if it names a related collection)."
        )

    def test_legacy_spellings_are_a_closed_set(self):
        """No new command may take a name the vocabulary has already retired.

        Pinning the set by value rather than by count means adding a legacy
        spelling fails with the name in the diff, and removing one — which
        happens when an alias is finally dropped — fails here too, so the
        table and the surface retire together.
        """
        in_use = {path[-1] for path in _resource_leaves() if verbs.classify_path(path) == "legacy"}
        expected = {
            "search",
            "get",
            "add",
            "set",
            "set-limit",
            "set-github-login",
            "set-owner",
            "set-scopes",
            "request-ownership",
            "ownership-requests",
            "withdraw-ownership",
        }
        assert in_use == expected, (
            f"Legacy spellings in use changed.\n  added: {sorted(in_use - expected)}\n"
            f"  removed: {sorted(expected - in_use)}\n"
            "A new command must not use a retired spelling — see LEGACY_SPELLINGS "
            "in cmpnd/cli/verbs.py for what to call it instead. If you removed an "
            "alias on purpose, update this set in the same change."
        )

    def test_aliased_legacy_spellings_reach_their_canonical_command(self):
        """Where a legacy name is kept alive as an alias, it runs the same
        handler as the canonical command and announces the replacement.

        The alias exists so scripts we cannot see keep working; an alias wired
        to a different handler, or one that never says what to use instead,
        fails both halves of that."""
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers()
        for module in _RESOURCE_MODULES:
            module.register(subparsers)

        def walk(choices: dict[str, argparse.ArgumentParser], path: tuple[str, ...]) -> None:
            for name, sub in choices.items():
                nested = [a for a in sub._actions if isinstance(a, argparse._SubParsersAction)]
                if nested:
                    for action in nested:
                        walk(action.choices, path + (name,))
                    continue
                dep = sub._defaults.get("_deprecated_as")
                if dep is None:
                    continue
                old, canonical = dep
                assert old == name, f"cmpnd {' '.join(path + (name,))} announces itself as {old!r}"
                assert verbs.LEGACY_SPELLINGS.get(old) == canonical, (
                    f"cmpnd {' '.join(path + (name,))} points at {canonical!r}, but "
                    f"LEGACY_SPELLINGS says {verbs.LEGACY_SPELLINGS.get(old)!r}."
                )
                sibling = choices.get(canonical)
                assert sibling is not None, (
                    f"cmpnd {' '.join(path + (old,))} is deprecated in favour of "
                    f"{canonical!r}, but no such sibling command is registered."
                )
                assert sub._defaults.get("func") is sibling._defaults.get("func"), (
                    f"cmpnd {' '.join(path + (old,))} and its replacement "
                    f"{canonical!r} run different handlers — the alias would drift."
                )

        walk(subparsers.choices, ())

    def test_vocabulary_tables_do_not_overlap(self):
        tables = {
            "CORE_VERBS": set(verbs.CORE_VERBS),
            "DOMAIN_VERBS": set(verbs.DOMAIN_VERBS),
            "RELATION_NOUNS": set(verbs.RELATION_NOUNS),
            "LEGACY_SPELLINGS": set(verbs.LEGACY_SPELLINGS),
        }
        for a, b in itertools.combinations(sorted(tables), 2):
            shared = tables[a] & tables[b]
            assert not shared, f"{a} and {b} both declare {sorted(shared)}; a name belongs to exactly one table."

    def test_declared_names_carry_a_reason(self):
        """A name earning an exception has to say why, or the table degrades
        into a list of everything anyone happened to type."""
        for table_name, table in (("DOMAIN_VERBS", verbs.DOMAIN_VERBS), ("RELATION_NOUNS", verbs.RELATION_NOUNS)):
            for name, reason in table.items():
                assert reason.strip(), f"{table_name}[{name!r}] has no reason recorded."
        for path, reason in verbs.COMMAND_SPELLINGS.items():
            assert reason.strip(), f"COMMAND_SPELLINGS[{path!r}] has no reason recorded."

    def test_each_command_spelling_names_a_command(self):
        """An entry for a command that does not exist would admit the word to whoever adds it next."""
        leaves = set(_resource_leaves())
        for path in verbs.COMMAND_SPELLINGS:
            assert path in leaves, f"COMMAND_SPELLINGS names `cmpnd {' '.join(path)}`, which is not a command"


class TestNoHardcodedCliHints:
    """No handler body should print a literal `cmpnd <verb>` string.

    Every user-facing invocation hint must go through ``_hint_*`` so it
    can branch on ``_SHELL_MODE``. Hardcoding ``"cmpnd run ..."`` in a
    handler would suggest a CLI command to a REPL user — Drew's exact
    drift concern. Exempt by design: the hint helpers themselves (they
    intentionally emit ``cmpnd <verb>`` in CLI mode) and ``register()``
    (where argparse ``epilog=`` / ``description=`` strings document
    ``cmpnd <verb>`` for ``--help``).
    """

    HANDLER_PATHS = (Path(__file__).resolve().parents[2] / "cmpnd" / "cli" / "commands" / "top.py",)

    # Matches a string-literal `cmpnd <known-verb>`. Other prefixes
    # (`cmpnd login`, `cmpnd auth`) are out of scope for this contract.
    _PATTERN = re.compile(r"""['"]cmpnd (?:ps|run|status|logs|inspect|deploy)\b""")

    _EXEMPT_FUNCS = {"register"}  # plus any name starting with `_hint_`

    def _exempt(self, func_name: str) -> bool:
        return func_name in self._EXEMPT_FUNCS or func_name.startswith("_hint_")

    def test_no_hardcoded_cli_verb_strings_outside_hint_helpers(self):
        import ast

        for path in self.HANDLER_PATHS:
            source = path.read_text()
            tree = ast.parse(source)
            lines = source.splitlines()
            offenders: list[tuple[str, int, str]] = []

            for node in ast.walk(tree):
                if not isinstance(node, ast.FunctionDef):
                    continue
                if self._exempt(node.name):
                    continue
                # Scan only the body's source-line range. ast preserves
                # end_lineno on 3.8+; both bounds are 1-indexed and inclusive.
                start = node.lineno
                end = node.end_lineno or start
                for i in range(start, end + 1):
                    line = lines[i - 1]
                    if self._PATTERN.search(line):
                        offenders.append((node.name, i, line.rstrip()))

            assert not offenders, (
                f"Hardcoded `cmpnd <verb>` strings outside hint helpers in {path.name}:\n"
                + "\n".join(f"  {fn} @ L{n}: {ln}" for fn, n, ln in offenders)
                + "\nRoute through cmpnd.cli.commands.top._hint_* so shell-mode users see "
                "the right form."
            )
