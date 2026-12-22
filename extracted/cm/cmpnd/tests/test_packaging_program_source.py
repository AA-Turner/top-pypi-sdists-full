"""Tests for cmpnd.packaging.generate_program_files — DSPy program codegen."""

import ast
import importlib
import sys
import tempfile
import typing
import unittest
import urllib.parse
from enum import Enum
from unittest import mock
from urllib.request import urlopen

import numpy
import pandas
import pydantic as pd
import pytest
from pydantic import BaseModel
from pydantic import BaseModel as RenamedBaseModel
from typing_extensions import TypedDict

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import packaging  # noqa: E402
from cmpnd import preview as cp  # noqa: E402
from cmpnd.packaging import ProgramFiles, generate_program_files  # noqa: E402
from cmpnd.preview import Durable  # noqa: E402


class _Source(str):
    """``program.py`` then ``entrypoint.py`` as one text to read, with the files they came from."""

    files: ProgramFiles


def generate_program_source(module, *, routes=()) -> _Source:
    """The generated Python a test reads: ``program.py``, then ``entrypoint.py``."""
    files = generate_program_files(module, routes=routes)
    source = _Source(files.program + "\n" + files.entrypoint)
    source.files = files
    return source


# ---------------------------------------------------------------------------
# Module-level functions for test_react_with_transitive_local_dependencies.
# Must be at module scope for LOAD_GLOBAL bytecode + inspect.getsource().
# ---------------------------------------------------------------------------


def _dep_search_urls(query: str) -> list[str]:
    """Build search engine URLs for the given query."""
    encoded = urllib.parse.quote(query)
    return [f"https://example.com/search?q={encoded}"]


def _dep_fetch_page(url: str) -> str:
    """Fetch the content of a URL and return it as text."""
    with urlopen(url) as resp:
        return resp.read().decode()


def _dep_wikipedia_search(query: str) -> list[str]:
    """Search for the given query using local URL builder."""
    return _dep_search_urls(query)


def _dep_get_wikipedia_page(title: str) -> str:
    """Fetch a Wikipedia page using local fetcher."""
    url = f"https://en.wikipedia.org/wiki/{title}"
    return _dep_fetch_page(url)


_PREFIX = "query: "


def _lookup(term: str = "abc") -> list[str] | cp.Error:
    return _dep_wikipedia_search(_PREFIX + term)


class _RenderReply(dspy.Signature):
    page: typing.Annotated[str, Durable] = dspy.OutputField()


class _Render(dspy.Module):
    def forward(self, text: str) -> _RenderReply:
        return dspy.Prediction(page=text)

    def ask(self, question: str) -> str:
        return _dep_search_urls(question)[0]


def test_generated_routes_bind_only_the_declared_handlers_on_the_rebuilt_module():
    module = _Render()
    routes = [cp.Route.get("/lookup", _lookup), cp.Route.post("/ask", module.ask), cp.Route.post("/page", module)]
    rebuilt = _exec_program(generate_program_source(module, routes=routes))
    lookup, ask, page = rebuilt._cmpnd_routes
    assert [route._manifest() for route in rebuilt._cmpnd_routes] == [route._manifest() for route in routes]
    assert lookup.handler() == ["https://example.com/search?q=query%3A%20abc"]
    assert ask.handler.__self__ is rebuilt
    assert ask.handler(question="hello") == "https://example.com/search?q=hello"
    assert page.handler is rebuilt
    assert page._manifest()["durable"] == ["page"]
    assert page._manifest()["inputs"] == ["text"]
    assert rebuilt(text="ordinary").page == "ordinary"


def test_generated_route_includes_local_helper_and_its_constant():
    prefix = "Hello "
    renderer = _Render()

    def format_name(name):
        return prefix + name

    def greet(name: str) -> str:
        return renderer(text=format_name(name)).page

    rebuilt = _exec_program(generate_program_source(renderer, routes=[cp.Route.get("/", greet)]))
    assert rebuilt._cmpnd_routes[0].handler(name="reader") == "Hello reader"


def test_generated_routes_share_a_helper_under_its_alias():
    def helper(value):
        return value + 1

    alias = helper

    def once(value: int) -> int:
        return alias(value)

    def twice(value: int) -> int:
        return alias(alias(value))

    routes = [cp.Route.get("/once", once), cp.Route.get("/twice", twice)]
    rebuilt = _exec_program(generate_program_source(_Render(), routes=routes))
    assert [route.handler(value=3) for route in rebuilt._cmpnd_routes] == [4, 5]


# ---------------------------------------------------------------------------
# AST helpers for structural assertions on generated source
# ---------------------------------------------------------------------------


def _parse_source(source: str) -> ast.Module:
    """Parse generated source and assert it's valid Python."""
    try:
        return ast.parse(source)
    except SyntaxError as exc:
        raise AssertionError(f"Generated source is not valid Python: {exc}") from exc


def _find_import(tree: ast.Module, module_name: str) -> bool:
    """True if tree contains 'import <module_name>'."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.Import):
            if any(alias.name == module_name for alias in node.names):
                return True
    return False


def _find_from_import(tree: ast.Module, module_name: str, name: str) -> bool:
    """True if tree contains 'from <module_name> import <name>' (possibly
    alongside other names on the same statement)."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ImportFrom) and node.module == module_name:
            if any(alias.name == name for alias in node.names):
                return True
    return False


def _find_import_as(tree: ast.Module, module_name: str, alias_name: str) -> bool:
    """True if tree contains 'import <module_name> as <alias_name>'."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.Import):
            if any(alias.name == module_name and alias.asname == alias_name for alias in node.names):
                return True
    return False


def _find_from_import_as(tree: ast.Module, module_name: str, name: str, alias_name: str) -> bool:
    """True if tree contains 'from <module_name> import <name> as <alias_name>'."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ImportFrom) and node.module == module_name:
            if any(alias.name == name and alias.asname == alias_name for alias in node.names):
                return True
    return False


def _find_assignment(tree: ast.Module, var_name: str) -> ast.Assign | None:
    """Find the first top-level assignment to var_name."""
    for node in ast.iter_child_nodes(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == var_name
        ):
            return node
    return None


def _find_class(tree: ast.Module, class_name: str) -> ast.ClassDef | None:
    """Find a top-level class definition by name."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return node
    return None


def _is_dspy_call(call: ast.Call, attr_name: str) -> bool:
    """True if call is dspy.<attr_name>(...)."""
    return (
        isinstance(call.func, ast.Attribute)
        and isinstance(call.func.value, ast.Name)
        and call.func.value.id == "dspy"
        and call.func.attr == attr_name
    )


def _first_str_arg(call: ast.Call) -> str | None:
    """Return the first positional string literal argument, or None."""
    if call.args and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
        return call.args[0].value
    return None


def _first_name_arg(call: ast.Call) -> str | None:
    """Return the first positional Name argument's id, or None."""
    if call.args and isinstance(call.args[0], ast.Name):
        return call.args[0].id
    return None


def _kwarg_list_names(call: ast.Call, keyword: str) -> list[str] | None:
    """Return Name ids from a keyword argument that is a List, or None."""
    for kw in call.keywords:
        if kw.arg == keyword and isinstance(kw.value, ast.List):
            return [elt.id for elt in kw.value.elts if isinstance(elt, ast.Name)]
    return None


def _find_function(tree: ast.Module, func_name: str) -> ast.FunctionDef | None:
    """Find a top-level function definition by name."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            return node
    return None


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def _exec_program(source: _Source):
    """Import the generated files as plain Python does and return the ``program`` they bind.

    This is the faithful repro for the typing-import bug: if a field annotation
    references a name (``Literal``/``Optional``/…) the generator failed to import, the
    import raises ``NameError`` here, as the import check and the worker would. The LM
    the entrypoint configures is put back afterwards, so no later test sees it.
    """
    lm = dspy.settings.lm
    with tempfile.TemporaryDirectory() as directory:
        for name, contents in source.files.members().items():
            with open(f"{directory}/{name}", "wb") as member:
                member.write(contents)
        sys.path.insert(0, directory)
        for name in ("program", "entrypoint"):
            sys.modules.pop(name, None)
        try:
            return importlib.import_module("entrypoint").program
        finally:
            sys.path.remove(directory)
            for name in ("program", "entrypoint"):
                sys.modules.pop(name, None)
            dspy.settings.configure(lm=lm)


def _exec_namespace(source: _Source) -> dict:
    """Execute ``program.py`` and return everything it defined, for a test that asserts
    on a class the program declares rather than on the program it builds."""
    ns: dict = {}
    exec(compile(source.files.program, "<generated>", "exec"), ns)  # noqa: S102 — test-only
    return ns


class TestSignatureTypingImports(unittest.TestCase):
    """CMP-106: field annotations using `typing` constructs must carry
    their imports into the generated source (and the annotation must
    survive intact), so the rebuilt program isn't a NameError."""

    def test_durable_output_survives_copied_and_reconstructed_signatures(self):
        class Report(dspy.Signature):
            title: str = dspy.InputField()
            page: typing.Annotated[
                str, cmpnd.preview.Durable, pd.Field(json_schema_extra={"contentMediaType": "text/html"})
            ] = dspy.OutputField()

        for module in (dspy.Predict(Report), dspy.ChainOfThought(Report)):
            with self.subTest(module=type(module).__name__):
                rebuilt = _exec_program(generate_program_source(module))
                page = rebuilt.predictors()[0].signature.output_fields["page"]
                self.assertIn(cmpnd.preview.Durable, page.metadata)
                self.assertEqual(page.json_schema_extra["contentMediaType"], "text/html")

    def test_durable_output_keeps_each_spelling_of_its_import(self):
        class Bare(dspy.Signature):
            title: str = dspy.InputField()
            page: typing.Annotated[str, Durable] = dspy.OutputField()

        class Aliased(dspy.Signature):
            title: str = dspy.InputField()
            page: typing.Annotated[str, cp.Durable] = dspy.OutputField()

        for signature in (Bare, Aliased):
            with self.subTest(signature=signature.__name__):
                rebuilt = _exec_program(generate_program_source(dspy.Predict(signature)))
                page = rebuilt.predictors()[0].signature.output_fields["page"]
                self.assertIn(cmpnd.preview.Durable, page.metadata)

    def test_chain_of_thought_literal_output_field(self):
        """ChainOfThought over a rich signature hits the synthetic
        _generate_signature_class path — the one that dropped the import."""

        class Classify(dspy.Signature):
            """Classify the sentiment of the text."""

            text: str = dspy.InputField()
            sentiment: typing.Literal["positive", "negative", "neutral"] = dspy.OutputField(desc="the polarity")

        module = dspy.ChainOfThought(Classify)
        source = generate_program_source(module)
        tree = _parse_source(source)

        # The import the bug dropped.
        self.assertTrue(
            _find_from_import(tree, "typing", "Literal"),
            f"expected 'from typing import Literal' in:\n{source}",
        )
        # The annotation survives — values not flattened to a bare name.
        self.assertIn('Literal["positive", "negative", "neutral"]', source.replace("'", '"'))
        # And the whole thing actually rebuilds without a NameError.
        rebuilt = _exec_program(source)
        self.assertIsNotNone(rebuilt)

    def test_predict_optional_field_user_signature(self):
        """Predict over a user-defined signature class takes the
        inspect.getsource path — same missing-import gap."""

        class Extract(dspy.Signature):
            """Pull an optional count out of the text."""

            text: str = dspy.InputField()
            count: typing.Optional[int] = dspy.OutputField()

        module = dspy.Predict(Extract)
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(
            _find_from_import(tree, "typing", "Optional"),
            f"expected 'from typing import Optional' in:\n{source}",
        )
        rebuilt = _exec_program(source)
        self.assertIsNotNone(rebuilt)

    def test_plain_types_emit_no_typing_import(self):
        """A signature with only str fields must not grow a spurious
        `from typing import ...` line — the fix is annotation-driven."""

        class Plain(dspy.Signature):
            """Echo."""

            q: str = dspy.InputField()
            a: str = dspy.OutputField()

        source = generate_program_source(dspy.ChainOfThought(Plain))
        self.assertNotIn("from typing import", source)
        self.assertIsNotNone(_exec_program(source))


class _CityTotals(dspy.Module):
    """A module whose forward computes with pandas and numpy, as a deployed one may."""

    def __init__(self):
        super().__init__()
        self.describe = dspy.Predict("summary -> answer")

    def forward(self, rows):
        totals = pandas.DataFrame.from_records(rows).groupby("city")["count"].sum()
        return self.describe(summary=f"{totals.to_string()} mean={numpy.mean(totals.to_numpy())}")


class TestGuestNativePackages(unittest.TestCase):
    """numpy and pandas ship in the worker's kernel, so a program that uses them packages."""

    def test_module_using_pandas_and_numpy_packages_their_imports(self):
        tree = _parse_source(generate_program_source(_CityTotals()))
        self.assertTrue(_find_import(tree, "pandas"))
        self.assertTrue(_find_import(tree, "numpy"))
        self.assertIsNotNone(_find_class(tree, "_CityTotals"))


class TestGenerateProgramSource(unittest.TestCase):
    def test_predict_inline_signature(self):
        """Program 2: dspy.Predict with an inline string signature.

        Expected source:

            import dspy

            program = dspy.Predict("subject -> haiku")
        """
        module = dspy.Predict("subject -> haiku")
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign, "Expected 'program = ...' assignment")
        self.assertIsInstance(assign.value, ast.Call)
        self.assertTrue(_is_dspy_call(assign.value, "Predict"))
        self.assertEqual(_first_str_arg(assign.value), "subject -> haiku")

    def test_predict_class_signature(self):
        '''Program 4: dspy.Predict with a class-based Signature.

        Expected source:

            import dspy

            class HaikuBot(dspy.Signature):
                """Write a classical haiku given the provided inputs."""
                location: str = dspy.InputField(desc="The setting of the poem")
                mood: str = dspy.InputField()
                haiku: str = dspy.OutputField()

            program = dspy.Predict(HaikuBot)
        '''

        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        module = dspy.Predict(HaikuBot)
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        # Class definition is preserved
        cls = _find_class(tree, "HaikuBot")
        self.assertIsNotNone(cls, "Expected class HaikuBot definition")

        # Instantiation references the class by name
        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign, "Expected 'program = ...' assignment")
        self.assertIsInstance(assign.value, ast.Call)
        self.assertTrue(_is_dspy_call(assign.value, "Predict"))
        self.assertEqual(_first_name_arg(assign.value), "HaikuBot")

    def test_chain_of_thought_inline_signature(self):
        """Program 5: dspy.ChainOfThought with an inline string signature.

        Expected source:

            import dspy

            program = dspy.ChainOfThought("question, answer -> reasoning, answer")
        """
        module = dspy.ChainOfThought("question -> answer")
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign, "Expected 'program = ...' assignment")
        self.assertIsInstance(assign.value, ast.Call)
        self.assertTrue(_is_dspy_call(assign.value, "ChainOfThought"))

    def test_chain_of_thought_class_signature(self):
        '''Program 5: dspy.ChainOfThought with a class-based Signature.

        ChainOfThought extends the signature with a 'reasoning' field,
        losing the original HaikuBot class reference. The generated source
        reconstructs a ProgramSignature class from field metadata,
        excluding the injected 'reasoning' field.

        Expected source:

            import dspy

            class ProgramSignature(dspy.Signature):
                """Write a classical haiku given the provided inputs."""
                location: str = dspy.InputField(desc='The setting of the poem')
                mood: str = dspy.InputField()
                haiku: str = dspy.OutputField()

            program = dspy.ChainOfThought(ProgramSignature)
        '''

        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        module = dspy.ChainOfThought(HaikuBot)
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        # Class definition is generated preserving field metadata
        sig_class = _find_class(tree, "ProgramSignature")
        self.assertIsNotNone(sig_class, "Expected ProgramSignature class definition")

        # The injected 'reasoning' field should NOT appear in the class
        self.assertNotIn(
            "reasoning",
            ast.dump(sig_class),
            "reasoning field should be excluded — ChainOfThought adds it",
        )

        # Instantiation references the generated class
        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign, "Expected 'program = ...' assignment")
        self.assertIsInstance(assign.value, ast.Call)
        self.assertTrue(_is_dspy_call(assign.value, "ChainOfThought"))
        self.assertEqual(_first_name_arg(assign.value), "ProgramSignature")

        # Field description is preserved in the source
        self.assertIn("The setting of the poem", source)

    def test_react_with_tool(self):
        '''Program 6: dspy.ReAct with a tool function.

        Expected source:

            import dspy

            class HaikuBot(dspy.Signature):
                ...

            def is_three_lines(text: str) -> bool:
                """Return True if the text has exactly three lines like a haiku."""
                return len(text.strip().splitlines()) == 3

            program = dspy.ReAct(HaikuBot, tools=[is_three_lines])
        '''

        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        def is_three_lines(text: str) -> bool:
            """Return True if the text has exactly three lines like a haiku."""
            return len(text.strip().splitlines()) == 3

        module = dspy.ReAct(HaikuBot, tools=[is_three_lines])
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        # Tool function definition is present with correct structure
        tool_fn = _find_function(tree, "is_three_lines")
        self.assertIsNotNone(tool_fn, "Expected is_three_lines function definition")

        # Has the text parameter with str annotation
        args = tool_fn.args
        self.assertEqual(len(args.args), 1)
        self.assertEqual(args.args[0].arg, "text")
        self.assertTrue(
            isinstance(args.args[0].annotation, (ast.Attribute, ast.Name)),
        )

        # Has bool return annotation
        self.assertIsNotNone(tool_fn.returns)

        # Has a docstring
        first_stmt = tool_fn.body[0]
        self.assertIsInstance(first_stmt, ast.Expr)
        self.assertIsInstance(first_stmt.value, ast.Constant)
        self.assertIn("three lines", first_stmt.value.value)

        # Body contains a return statement
        return_stmts = [n for n in ast.walk(tool_fn) if isinstance(n, ast.Return)]
        self.assertEqual(len(return_stmts), 1)

        # Signature class is preserved (HaikuBot source is recoverable)
        sig_class = _find_class(tree, "HaikuBot")
        self.assertIsNotNone(sig_class, "Expected HaikuBot class definition")

        # Instantiation passes tools kwarg
        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign, "Expected 'program = ...' assignment")
        self.assertIsInstance(assign.value, ast.Call)
        self.assertTrue(_is_dspy_call(assign.value, "ReAct"))
        self.assertEqual(_first_name_arg(assign.value), "HaikuBot")
        self.assertEqual(_kwarg_list_names(assign.value, "tools"), ["is_three_lines"])

    def test_react_with_multiple_tools_and_imports(self):
        """Program 6 (wikipedia variant): two tools with different import styles.

        search_urls uses 'import urllib.parse' style (urllib.parse.quote).
        fetch_page uses 'from urllib.request import urlopen' style.
        Both import statements should appear at the top of the generated source.

        Expected source:

            import dspy

            import urllib.parse
            from urllib.request import urlopen

            class HaikuBot(dspy.Signature):
                ...

            def search_urls(query: str) -> list[str]:
                ...
                encoded = urllib.parse.quote(query)
                ...

            def fetch_page(url: str) -> str:
                ...
                with urlopen(url) as resp:
                ...

            program = dspy.ReAct(HaikuBot, tools=[search_urls, fetch_page])
        """

        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        def search_urls(query: str) -> list[str]:
            """Build a list of search engine URLs for the given query."""
            encoded = urllib.parse.quote(query)
            return [f"https://example.com/search?q={encoded}"]

        def fetch_page(url: str) -> str:
            """Fetch the content of a URL and return it as text."""
            with urlopen(url) as resp:
                return resp.read().decode()

        module = dspy.ReAct(HaikuBot, tools=[search_urls, fetch_page])
        source = generate_program_source(module)
        tree = _parse_source(source)

        # Both tool function definitions are present
        self.assertIsNotNone(_find_function(tree, "search_urls"))
        self.assertIsNotNone(_find_function(tree, "fetch_page"))

        # Top-level import statements are emitted for each tool's dependency
        self.assertIn("import urllib.parse", source)
        self.assertIn("from urllib.request import urlopen", source)

        # Instantiation lists both tools in order
        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign)
        self.assertTrue(_is_dspy_call(assign.value, "ReAct"))
        self.assertEqual(
            _kwarg_list_names(assign.value, "tools"),
            ["search_urls", "fetch_page"],
        )

    def test_react_with_transitive_local_dependencies(self):
        """ReAct tools that call local helpers: all definitions + imports come through.

        _dep_wikipedia_search calls _dep_search_urls (which uses urllib.parse).
        _dep_get_wikipedia_page calls _dep_fetch_page (which uses urlopen).
        The generated source must include all four function definitions and
        both stdlib import statements, even though only the two wrapper
        functions are passed as tools.

        Expected source:

            import dspy

            import urllib.parse
            from urllib.request import urlopen

            def _dep_wikipedia_search(query: str) -> list[str]:
                ...
                return _dep_search_urls(query)

            def _dep_search_urls(query: str) -> list[str]:
                ...
                encoded = urllib.parse.quote(query)
                ...

            def _dep_get_wikipedia_page(title: str) -> str:
                ...
                return _dep_fetch_page(url)

            def _dep_fetch_page(url: str) -> str:
                ...
                with urlopen(url) as resp:
                ...

            class HaikuBot(dspy.Signature):
                ...

            program = dspy.ReAct(HaikuBot, tools=[_dep_wikipedia_search, _dep_get_wikipedia_page])
        """

        class HaikuBot(dspy.Signature):
            """Write a classical haiku given the provided inputs."""

            location: str = dspy.InputField(desc="The setting of the poem")
            mood: str = dspy.InputField()
            haiku: str = dspy.OutputField()

        module = dspy.ReAct(
            HaikuBot,
            tools=[_dep_wikipedia_search, _dep_get_wikipedia_page],
        )
        source = generate_program_source(module)
        tree = _parse_source(source)

        # The two tools are present
        self.assertIsNotNone(_find_function(tree, "_dep_wikipedia_search"))
        self.assertIsNotNone(_find_function(tree, "_dep_get_wikipedia_page"))

        # Their local dependencies are also present (transitive extraction)
        self.assertIsNotNone(
            _find_function(tree, "_dep_search_urls"),
            "Transitive dependency _dep_search_urls should be in generated source",
        )
        self.assertIsNotNone(
            _find_function(tree, "_dep_fetch_page"),
            "Transitive dependency _dep_fetch_page should be in generated source",
        )

        # Stdlib imports from the transitive deps are at the top
        self.assertIn("import urllib.parse", source)
        self.assertIn("from urllib.request import urlopen", source)

        # Instantiation lists only the direct tools
        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign)
        self.assertTrue(_is_dspy_call(assign.value, "ReAct"))
        self.assertEqual(
            _kwarg_list_names(assign.value, "tools"),
            ["_dep_wikipedia_search", "_dep_get_wikipedia_page"],
        )

    def test_composed_module_ensemble(self):
        '''Program 7: user-defined dspy.Module with multiple sub-modules.

        A composed Module subclass is emitted via inspect.getsource()
        as a complete class definition into program.py, and entrypoint.py
        builds it with no arguments.

        Expected source:

            import dspy

            class _EnsembleModule(dspy.Module):
                """Summarize text, then judge quality — a two-step ensemble."""

                def __init__(self):
                    super().__init__()
                    self.summarize = dspy.Predict("text -> summary")
                    self.judge = dspy.ChainOfThought("summary -> quality_score")

                def forward(self, text: str):
                    summary = self.summarize(text=text)
                    verdict = self.judge(summary=summary.summary)
                    return dspy.Prediction(
                        summary=summary.summary,
                        quality_score=verdict.quality_score,
                    )
        '''

        class _EnsembleModule(dspy.Module):
            """Summarize text, then judge quality — a two-step ensemble."""

            def __init__(self):
                super().__init__()
                self.summarize = dspy.Predict("text -> summary")
                self.judge = dspy.ChainOfThought("summary -> quality_score")

            def forward(self, text: str):
                summary = self.summarize(text=text)
                verdict = self.judge(summary=summary.summary)
                return dspy.Prediction(
                    summary=summary.summary,
                    quality_score=verdict.quality_score,
                )

        module = _EnsembleModule()
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        # User-defined class is preserved in full
        cls = _find_class(tree, "_EnsembleModule")
        self.assertIsNotNone(cls, "Expected _EnsembleModule class definition")

        # Class has __init__ and forward methods
        method_names = [node.name for node in ast.iter_child_nodes(cls) if isinstance(node, ast.FunctionDef)]
        self.assertIn("__init__", method_names)
        self.assertIn("forward", method_names)

        # The entrypoint builds the class with no arguments.
        assign = _find_assignment(tree, "program")
        self.assertIsNotNone(assign)
        self.assertEqual(ast.unparse(assign.value), "_EnsembleModule()")

    def test_composed_module_with_function_dependencies(self):
        """Program 7: user-defined Module whose __init__ references external functions.

        The ensemble passes _dep_search_urls and _dep_fetch_page as tools
        to an inner ReAct. get_callable_source() on __init__ discovers
        these as local_dependencies and their definitions + stdlib imports
        are included transitively.

        Expected source:

            import dspy

            import urllib.parse
            from urllib.request import urlopen

            def _dep_fetch_page(url: str) -> str:
                ...

            def _dep_search_urls(query: str) -> list[str]:
                ...

            class _ToolEnsemble(dspy.Module):
                def __init__(self):
                    ...
                    self.writer = dspy.ReAct(..., tools=[_dep_search_urls, _dep_fetch_page])
                    ...

                def forward(self, location: str, mood: str):
                    ...
        """

        class _ToolEnsemble(dspy.Module):
            """Ensemble that uses external tool functions."""

            def __init__(self):
                super().__init__()
                self.writer = dspy.ReAct(
                    "location, mood -> haiku",
                    tools=[_dep_search_urls, _dep_fetch_page],
                )
                self.judge = dspy.ChainOfThought("haiku -> score")

            def forward(self, location: str, mood: str):
                result = self.writer(location=location, mood=mood)
                return self.judge(haiku=result.haiku)

        module = _ToolEnsemble()
        source = generate_program_source(module)
        tree = _parse_source(source)

        self.assertTrue(_find_import(tree, "dspy"))

        # Class definition is preserved
        cls = _find_class(tree, "_ToolEnsemble")
        self.assertIsNotNone(cls, "Expected _ToolEnsemble class definition")

        # Functions referenced from __init__ are included
        self.assertIsNotNone(
            _find_function(tree, "_dep_search_urls"),
            "Expected _dep_search_urls from __init__ tool reference",
        )
        self.assertIsNotNone(
            _find_function(tree, "_dep_fetch_page"),
            "Expected _dep_fetch_page from __init__ tool reference",
        )

        # Their stdlib imports are at the top
        self.assertIn("import urllib.parse", source)
        self.assertIn("from urllib.request import urlopen", source)

    def test_includes_lm_config_when_set(self):
        """LM configuration is captured when dspy.configure(lm=...) is active.

        Expected source:

            import dspy

            dspy.configure(lm=dspy.LM("groq/llama-3.1-8b-instant", temperature=0.5))

            program = dspy.Predict("question -> answer")
        """
        lm = dspy.LM("groq/llama-3.1-8b-instant", temperature=0.5)
        with dspy.context(lm=lm):
            module = dspy.Predict("question -> answer")
            source = generate_program_source(module)
            self.assertIn("groq/llama-3.1-8b-instant", source)
            self.assertIn('dspy.configure(lm=dspy.LM("groq/llama-3.1-8b-instant"', source)

    def test_lm_config_carries_only_allow_listed_kwargs(self):
        """A provider credential set on the LM never reaches the deployed source.

        ``dspy.LM.dump_state()`` keeps every constructor kwarg except ``api_key``,
        so cloud credentials such as ``aws_secret_access_key`` survive into it.
        The worker spends the deployment's sealed credential, so the source names
        only kwargs known to be safe and still runs.
        """
        lm = dspy.LM(
            "bedrock/anthropic.claude-3-haiku",
            temperature=0.5,
            num_retries=2,
            api_key="secret-api-key",
            api_base="https://secret-host.invalid",
            aws_access_key_id="secret-access-key-id",
            aws_secret_access_key="secret-access-key",
            aws_session_token="secret-session-token",
            azure_ad_token="secret-azure-token",
            vertex_credentials='{"private_key": "secret-vertex"}',
            extra_headers={"Authorization": "Bearer secret-header"},
            unknown_future_kwarg="secret-unknown",
        )
        with dspy.context(lm=lm):
            source = generate_program_source(dspy.Predict("question -> answer"))
        self.assertNotIn("secret", source)
        lm_line = next(line for line in source.splitlines() if line.startswith("dspy.configure(lm=dspy.LM("))
        self.assertIn("temperature=0.5", lm_line)
        self.assertIn("num_retries=2", lm_line)
        # The rebuilt LM constructs, so the allow-list names only real dspy.LM kwargs.
        # Only the LM expression runs: dspy.configure would leave this LM in the shared
        # settings for every later test.
        namespace: dict[str, typing.Any] = {"dspy": dspy}
        exec("lm = " + lm_line.removeprefix("dspy.configure(lm=").removesuffix(")"), namespace)
        self.assertEqual(namespace["lm"].kwargs["temperature"], 0.5)

    def test_lm_config_keeps_a_model_type_dspy_does_not_default_to(self):
        """The platform runs the LM on the wire DSPy selects for it, so a stated
        ``model_type`` reaches the deployed source, and DSPy's own default stays out of it,
        so the kernel line's DSPy applies its own default as it does to a program written
        by hand."""
        import inspect

        default = inspect.signature(dspy.LM.__init__).parameters["model_type"].default
        stated = "chat" if default != "chat" else "responses"
        for model_type, expected in ((stated, f"model_type={stated!r}"), (default, None)):
            with self.subTest(model_type=model_type):
                lm = dspy.LM("openai/gpt-6.1-sol", model_type=model_type)
                with dspy.context(lm=lm):
                    source = generate_program_source(dspy.Predict("question -> answer"))
                lm_line = next(line for line in source.splitlines() if line.startswith("dspy.configure(lm=dspy.LM("))
                if expected is None:
                    self.assertNotIn("model_type", lm_line)
                else:
                    self.assertIn(expected, lm_line)


class TestProgramStatePackaging(unittest.TestCase):
    """CMP-289: a deployed program must carry its optimized *state* (demos and
    instructions), not just structural shape. Packaging writes
    ``module.dump_state()`` to ``program.json``, and the generated entrypoint
    loads it into the program it builds. These import the generated files the way
    the import check and the worker do and read state off the rebuilt program."""

    def test_demos_survive_round_trip(self):
        """The reproduced, version-independent regression: few-shot demos are
        dropped today. They must survive packaging."""
        module = dspy.ChainOfThought("message -> action")
        module.predict.demos = [
            dspy.Example(message="buy crypto now", reasoning="spam link", action="delete").with_inputs("message")
        ]

        source = generate_program_source(module)
        rebuilt = _exec_program(source)

        demos = rebuilt.predict.demos
        self.assertEqual(len(demos), 1, f"expected the demo to survive, got {demos!r} in:\n{source}")
        self.assertEqual(demos[0]["message"], "buy crypto now")
        self.assertEqual(demos[0]["action"], "delete")

    def test_optimized_instructions_survive_round_trip(self):
        """Instructions an optimizer rewrote in memory must be the ones served,
        not the on-disk docstring."""

        class Sig(dspy.Signature):
            """original on-disk instructions."""

            message: str = dspy.InputField()
            action: str = dspy.OutputField()

        module = dspy.ChainOfThought(Sig)
        module.predict.signature = module.predict.signature.with_instructions("OPTIMIZED: pick one label.")

        source = generate_program_source(module)
        rebuilt = _exec_program(source)

        self.assertEqual(rebuilt.predict.signature.instructions, "OPTIMIZED: pick one label.")

    def test_bare_program_round_trips(self):
        """A program with no optimized state still execs cleanly — load_state on
        an unoptimized module is a no-op, not an error."""
        module = dspy.Predict("question -> answer")
        rebuilt = _exec_program(generate_program_source(module))
        self.assertEqual(list(rebuilt.signature.input_fields), ["question"])
        self.assertEqual(list(rebuilt.signature.output_fields), ["answer"])

    def test_composed_module_children_carry_state(self):
        """A composed module's nested predictors keep their optimized state: the
        whole program's ``dump_state()`` travels as ``program.json``, and one
        ``load_state`` on the rebuilt program restores every child."""

        class _StateApp(dspy.Module):
            def __init__(self):
                super().__init__()
                self.classify = dspy.Predict("message -> action")
                self.cot = dspy.ChainOfThought("q -> a")

            def forward(self, message, q):
                return self.classify(message=message), self.cot(q=q)

        module = _StateApp()
        module.classify.demos = [dspy.Example(message="buy crypto now", action="delete").with_inputs("message")]

        source = generate_program_source(module)
        rebuilt = _exec_program(source)

        self.assertNotIn("buy crypto now", source, "state is data in program.json, not Python")
        self.assertEqual(rebuilt.classify.demos[0]["message"], "buy crypto now")
        self.assertEqual(rebuilt.dump_state(), module.dump_state())

    def test_lm_line_drops_dspy_state_markers(self):
        """CMP-289: dspy's dump_state() can emit internal marker keys (e.g.
        ``_dspy_lm_class``) that load_state() pops but a raw ``dspy.LM(**kwargs)``
        call would forward to litellm as a bogus constructor kwarg (a 502 on the
        dspy versions that emit it). The generated LM line must drop them."""
        lm = dspy.LM("openai/gpt-4o-mini", temperature=0.3)
        poisoned = {
            "model": "openai/gpt-4o-mini",
            "model_type": "chat",
            "temperature": 0.3,
            "_dspy_lm_class": "dspy.clients.lm.LM",
        }
        with mock.patch.object(lm, "dump_state", return_value=poisoned):
            with dspy.context(lm=lm):
                source = generate_program_source(dspy.Predict("q -> a"))

        self.assertNotIn("_dspy_lm_class", source)
        # The surviving kwargs still construct an LM cleanly.
        rebuilt = _exec_program(source)
        self.assertIsNotNone(rebuilt)


def _tool_at_module_scope(city: str) -> str:
    """Look up a city's weather."""
    return f"sunny in {city}"


class TestWhereAModuleKeepsItsTools(unittest.TestCase):
    """One lookup, and it has to answer for every tool-using DSPy module.

    `dspy.ReAct` keeps its tools in a `tools` dict. `dspy.RLM` keeps the user's in
    `_user_tools` and exposes a `tools` property over it. The failure mode if the lookup
    misses is silence rather than an error: a tool-using program packages with no tools,
    deploys, and *answers* — badly — so these pin the DSPy contract the lookup depends on
    and go red when a release moves it.
    """

    def test_react_keeps_its_tools_where_the_lookup_reads(self):
        module = dspy.ReAct("question -> answer", tools=[dspy.Tool(_tool_at_module_scope)])
        self.assertIn("_tool_at_module_scope", packaging.module_tools(module))

    def test_rlm_keeps_its_tools_where_the_lookup_reads(self):
        module = dspy.RLM("question -> answer", tools=[_tool_at_module_scope])
        self.assertIn("_tool_at_module_scope", packaging.module_tools(module))

    def test_the_private_attribute_is_read_when_the_property_is_gone(self):
        """The backstop, exercised directly: a DSPy release that drops RLM's `tools`
        property must not turn into a program deployed with no tools."""

        class _RlmWithoutTheProperty:
            def __init__(self) -> None:
                self._user_tools = {"_tool_at_module_scope": dspy.Tool(_tool_at_module_scope)}

        self.assertIn("_tool_at_module_scope", packaging.module_tools(_RlmWithoutTheProperty()))

    def test_a_module_with_no_tools_answers_an_empty_dict(self):
        self.assertEqual(packaging.module_tools(dspy.Predict("q -> a")), {})

    def test_an_rlms_tools_reach_the_generated_source(self):
        source = generate_program_source(dspy.RLM("question -> answer", tools=[_tool_at_module_scope]))
        self.assertIn("def _tool_at_module_scope(city: str) -> str:", source)
        self.assertIn("tools=[_tool_at_module_scope]", source)


# ---------------------------------------------------------------------------
# Annotation types for TestInlinedTypeBaseImports. At module scope so
# inspect.getsource() recovers them the way it does from a user's deploy file,
# and written with bare base names — the spelling the packager copies verbatim
# and then has to supply an import for.
# ---------------------------------------------------------------------------


class _Genre(TypedDict):
    name: str
    confidence: float


class _Mood(Enum):
    CALM = "calm"
    TENSE = "tense"


class _Summary(BaseModel):
    headline: str


class _Verdict(_Summary):
    """A user-written base class, so the base is not importable worker-side."""

    certain: bool


class _AliasedModuleSummary(pd.BaseModel):
    """A base reached through an aliased module — the `import pydantic as pd`
    spelling. Nothing in the runtime class says `pd`; only the source does."""

    headline: str


class _RenamedBaseSummary(RenamedBaseModel):
    """A base imported under a name of the user's choosing."""

    headline: str


# A base built at runtime: `inspect` can name it but cannot find its text, because
# there is no `class _RuntimeBuiltBase` anywhere in this file to find.
_RuntimeBuiltBase = type(BaseModel)(
    "_RuntimeBuiltBase",
    (BaseModel,),
    {"__annotations__": {"headline": str}, "__module__": __name__, "__qualname__": "_RuntimeBuiltBase"},
)


class _NeedsARuntimeBuiltBase(_RuntimeBuiltBase):
    """Recoverable itself, and names a base that is not."""

    certain: bool


class TestInlinedTypeBaseImports(unittest.TestCase):
    """A type the packager inlines by copying its source must carry the import
    its BASE CLASS needs.

    The annotation walk that supplies imports sees field annotations only, and a
    base class is not an annotation — so `class Genre(TypedDict):` was emitted
    with nothing importing `TypedDict`. Deploy reported ready and the first run
    raised `NameError: name 'TypedDict' is not defined`, which is why every test
    here also execs the source it asserts on.
    """

    def test_typeddict_base_import_is_emitted(self):
        class Classify(dspy.Signature):
            """Classify the text."""

            text: str = dspy.InputField()
            genre: _Genre = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        self.assertIn("class _Genre(TypedDict):", source)
        self.assertTrue(
            _find_from_import(_parse_source(source), "typing_extensions", "TypedDict"),
            f"expected 'from typing_extensions import TypedDict' in:\n{source}",
        )
        self.assertIsNotNone(_exec_program(source))

    def test_enum_base_import_is_emitted(self):
        class Classify(dspy.Signature):
            """Read the mood."""

            text: str = dspy.InputField()
            mood: _Mood = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        self.assertIn("class _Mood(Enum):", source)
        self.assertTrue(
            _find_from_import(_parse_source(source), "enum", "Enum"),
            f"expected 'from enum import Enum' in:\n{source}",
        )
        self.assertIsNotNone(_exec_program(source))

    def test_pydantic_base_import_names_the_module_users_import_from(self):
        """`BaseModel` lives in `pydantic.main` and is written `from pydantic
        import BaseModel`, so the emitted import has to name the public module
        rather than the private one the class reports."""

        class Classify(dspy.Signature):
            """Summarize the text."""

            text: str = dspy.InputField()
            summary: _Summary = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        tree = _parse_source(source)
        self.assertIn("class _Summary(BaseModel):", source)
        self.assertTrue(
            _find_from_import(tree, "pydantic", "BaseModel"),
            f"expected 'from pydantic import BaseModel' in:\n{source}",
        )
        self.assertFalse(
            _find_from_import(tree, "pydantic.main", "BaseModel"),
            f"the private module must not be the one imported:\n{source}",
        )
        self.assertIsNotNone(_exec_program(source))

    def test_the_qualified_spelling_of_a_base_also_resolves(self):
        """The inlined class text alone doesn't say whether the user wrote
        `TypedDict` or `typing_extensions.TypedDict`, so a bare
        `import typing_extensions` backstops the qualified form the same way it
        does for field annotations."""

        class Classify(dspy.Signature):
            """Classify the text."""

            text: str = dspy.InputField()
            genre: _Genre = dspy.OutputField()

        tree = _parse_source(generate_program_source(dspy.Predict(Classify)))
        self.assertTrue(_find_import(tree, "typing_extensions"))

    def test_a_user_written_base_is_inlined_rather_than_imported(self):
        """A base the user wrote themselves has no module to import in the
        worker — it has to reach the program by being inlined ahead of the
        subclass that names it."""

        class Classify(dspy.Signature):
            """Judge the text."""

            text: str = dspy.InputField()
            verdict: _Verdict = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        self.assertIn("class _Summary(BaseModel):", source)
        self.assertIn("class _Verdict(_Summary):", source)
        self.assertLess(
            source.index("class _Summary(BaseModel):"),
            source.index("class _Verdict(_Summary):"),
            f"a base must be defined before the subclass that names it:\n{source}",
        )
        self.assertNotIn("import _Summary", source)
        self.assertIsNotNone(_exec_program(source))

    def test_every_inlined_type_gets_its_own_base(self):
        class Classify(dspy.Signature):
            """Classify the text every which way."""

            text: str = dspy.InputField()
            genre: _Genre = dspy.OutputField()
            mood: _Mood = dspy.OutputField()
            summary: _Summary = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        tree = _parse_source(source)
        self.assertTrue(_find_from_import(tree, "typing_extensions", "TypedDict"), source)
        self.assertTrue(_find_from_import(tree, "enum", "Enum"), source)
        self.assertTrue(_find_from_import(tree, "pydantic", "BaseModel"), source)
        self.assertIsNotNone(_exec_program(source))

    def test_a_base_reached_through_an_aliased_module_resolves(self):
        """The inlined class text is copied verbatim, so the base it spells is the
        base the program has to resolve. `class X(pd.BaseModel)` needs `pd` bound to
        the pydantic module — the class alone says only that its base is
        `pydantic.main.BaseModel`, which is a different name."""

        class Classify(dspy.Signature):
            """Summarize the text."""

            text: str = dspy.InputField()
            summary: _AliasedModuleSummary = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        self.assertIn("class _AliasedModuleSummary(pd.BaseModel):", source)
        self.assertTrue(
            _find_import_as(_parse_source(source), "pydantic", "pd"),
            f"expected 'import pydantic as pd' in:\n{source}",
        )
        namespace = _exec_namespace(source)
        self.assertIsInstance(namespace.get("_AliasedModuleSummary"), type)

    def test_a_base_imported_under_another_name_resolves(self):
        """Same reasoning one step along: the source says `RenamedBaseModel`, so
        that is the name the import has to bind."""

        class Classify(dspy.Signature):
            """Summarize the text."""

            text: str = dspy.InputField()
            summary: _RenamedBaseSummary = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Classify))
        self.assertIn("class _RenamedBaseSummary(RenamedBaseModel):", source)
        self.assertTrue(
            _find_from_import_as(_parse_source(source), "pydantic", "BaseModel", "RenamedBaseModel"),
            f"expected 'from pydantic import BaseModel as RenamedBaseModel' in:\n{source}",
        )
        namespace = _exec_namespace(source)
        self.assertIsInstance(namespace.get("_RenamedBaseSummary"), type)

    def test_a_base_whose_source_cannot_be_recovered_refuses_the_package(self):
        """A base built at runtime has no text to inline, and the subclass that
        names it does. Packaging the pair would ship a program that raises
        NameError on its first call, so the deploy is refused here instead."""

        class Classify(dspy.Signature):
            """Judge the text."""

            text: str = dspy.InputField()
            verdict: _NeedsARuntimeBuiltBase = dspy.OutputField()

        with self.assertRaises(ValueError) as caught:
            generate_program_source(dspy.Predict(Classify))
        message = str(caught.exception)
        self.assertIn("_NeedsARuntimeBuiltBase", message)
        self.assertIn("_RuntimeBuiltBase", message)

    def test_a_base_naming_something_its_module_does_not_carry_is_refused(self):
        """The root of a base expression is resolved where the class was written.
        A root that resolves to nothing there is a name the generated program could
        not bind either, so it is refused rather than emitted."""

        with self.assertRaises(ValueError) as caught:
            packaging._collect_inlined_base_imports(
                _Summary,
                "class _Summary(nowhere.BaseModel):\n    headline: str\n",
                set(),
                set(),
            )
        self.assertIn("nowhere", str(caught.exception))

    def test_a_signature_with_no_inlined_type_grows_no_base_import(self):
        """The collection is driven by what was actually inlined, so a plain
        signature must not pick up `from enum import Enum` and friends."""

        class Plain(dspy.Signature):
            """Echo."""

            q: str = dspy.InputField()
            a: str = dspy.OutputField()

        source = generate_program_source(dspy.Predict(Plain))
        self.assertNotIn("from enum import", source)
        self.assertNotIn("from pydantic import", source)
        self.assertNotIn("from typing import", source)
