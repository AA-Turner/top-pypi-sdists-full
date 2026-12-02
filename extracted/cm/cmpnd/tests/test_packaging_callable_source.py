"""Tests for cmpnd.packaging.get_callable_source — function source + import recovery."""

import unittest
import urllib.parse
import urllib.parse as up  # noqa: F811 — aliased import for test_detects_import_as_alias
from urllib.request import urlopen
from urllib.request import urlopen as fetch  # noqa: F811 — aliased import for test_detects_from_import_as_alias

import pytest

wikipedia = pytest.importorskip("wikipedia")
pytest.importorskip("dspy")

from cmpnd.packaging import ImportEntry, get_callable_source  # noqa: E402

# ---------------------------------------------------------------------------
# Module-level functions for test_local_dependency_with_stdlib_imports.
# Must be at module scope so they use LOAD_GLOBAL (not closures) AND
# so inspect.getsource() can recover their source from this file.
# ---------------------------------------------------------------------------


def _test_search_urls(query: str) -> list[str]:
    """Build search engine URLs for the given query."""
    encoded = urllib.parse.quote(query)
    return [f"https://example.com/search?q={encoded}"]


def _test_fetch_page(url: str) -> str:
    """Fetch the content of a URL and return it as text."""
    with urlopen(url) as resp:
        return resp.read().decode()


def _test_wikipedia_search(query: str) -> list[str]:
    """Search for the given query using local URL builder."""
    return _test_search_urls(query)


def _test_get_wikipedia_page(title: str) -> str:
    """Fetch a Wikipedia page using local fetcher."""
    url = f"https://en.wikipedia.org/wiki/{title}"
    return _test_fetch_page(url)


class TestGetCallableSource(unittest.TestCase):
    def test_simple_function(self):
        """A plain function with no external dependencies.

        Expected: source contains the def, imports and comments are empty.
        """

        def greet(name: str) -> str:
            """Say hello."""
            return f"hello {name}"

        result = get_callable_source(greet)
        self.assertIsNotNone(result)
        self.assertIn("def greet", result.source)
        self.assertEqual(result.imports, [])
        self.assertEqual(result.comments, [])

    def test_detects_import_style(self):
        """'import urllib.parse' style: function uses urllib.parse.quote().

        Expected imports: [('urllib.parse', None, None)]
        Rendered as: import urllib.parse
        """

        def search_urls(query: str) -> list[str]:
            """Build a list of search engine URLs for the given query."""
            encoded = urllib.parse.quote(query)
            return [f"https://example.com/search?q={encoded}"]

        result = get_callable_source(search_urls)
        self.assertIsNotNone(result)
        self.assertIn(ImportEntry("urllib.parse"), result.imports)
        self.assertIn("def search_urls", result.source)

    def test_detects_from_import_style(self):
        """'from urllib.request import urlopen' style: function uses urlopen().

        Expected imports: [('urllib.request', 'urlopen', None)]
        Rendered as: from urllib.request import urlopen
        """

        def fetch_page(url: str) -> str:
            """Fetch the content of a URL and return it as text."""
            with urlopen(url) as resp:
                return resp.read().decode()

        result = get_callable_source(fetch_page)
        self.assertIsNotNone(result)
        self.assertIn(ImportEntry("urllib.request", "urlopen"), result.imports)

    def test_detects_both_import_styles(self):
        """Two functions using different import styles get the right tuples.

        search_urls uses urllib.parse (module in globals) ->
            ('urllib.parse', None, None) = import urllib.parse
        fetch_page uses urlopen (callable in globals) ->
            ('urllib.request', 'urlopen', None) = from urllib.request import urlopen
        """

        def search_urls(query: str) -> list[str]:
            """Build a list of search engine URLs for the given query."""
            encoded = urllib.parse.quote(query)
            return [f"https://example.com/search?q={encoded}"]

        def fetch_page(url: str) -> str:
            """Fetch the content of a URL and return it as text."""
            with urlopen(url) as resp:
                return resp.read().decode()

        result_search = get_callable_source(search_urls)
        result_fetch = get_callable_source(fetch_page)
        self.assertIn(ImportEntry("urllib.parse"), result_search.imports)
        self.assertIn(ImportEntry("urllib.request", "urlopen"), result_fetch.imports)

    def test_detects_import_as_alias(self):
        """'import urllib.parse as up': alias differs from module name.

        Expected imports: [('urllib.parse', None, 'up')]
        Rendered as: import urllib.parse as up
        """

        def search(query: str) -> list[str]:
            encoded = up.quote(query)
            return [f"https://example.com/search?q={encoded}"]

        result = get_callable_source(search)
        self.assertIsNotNone(result)
        self.assertIn(ImportEntry("urllib.parse", alias="up"), result.imports)

    def test_detects_from_import_as_alias(self):
        """'from urllib.request import urlopen as fetch': alias differs from name.

        Expected imports: [('urllib.request', 'urlopen', 'fetch')]
        Rendered as: from urllib.request import urlopen as fetch
        """

        def get_page(url: str) -> str:
            with fetch(url) as resp:
                return resp.read().decode()

        result = get_callable_source(get_page)
        self.assertIsNotNone(result)
        self.assertIn(ImportEntry("urllib.request", "urlopen", "fetch"), result.imports)

    def test_no_imports_for_builtins(self):
        """A function using only builtins: imports should be empty."""

        def add(a: int, b: int) -> int:
            return a + b

        result = get_callable_source(add)
        self.assertIsNotNone(result)
        self.assertEqual(result.imports, [])

    def test_returns_none_for_builtin_function(self):
        """Built-in C functions (len, print) have no recoverable source."""
        result = get_callable_source(len)
        self.assertIsNone(result)

    def test_raises_for_third_party_import(self):
        """Third-party module in globals: ValueError with 'not available'.

        Uses real 'import wikipedia' (dev dependency). The function
        references wikipedia.search() which is detected as a non-stdlib
        import and rejected.
        """

        def wikipedia_search(query: str) -> list[str]:
            """Search Wikipedia for the given query."""
            return wikipedia.search(query)

        with self.assertRaises(ValueError) as ctx:
            get_callable_source(wikipedia_search)

        self.assertIn("wikipedia", str(ctx.exception))
        self.assertIn("not available in the deploy runtime", str(ctx.exception))

    def test_raises_for_unresolved_reference(self):
        """Module never imported at all: ValueError with 'not defined'.

        Unlike test_raises_for_third_party_import (module exists in
        globals but is non-stdlib), here 'wookiepedia' is not in
        globals or sys.modules. The function would NameError at
        runtime. Detected via LOAD_GLOBAL bytecode inspection.
        """
        exec(
            "def wookiepedia_search(query: str) -> list[str]:\n"
            '    """Search Wookiepedia."""\n'
            "    return wookiepedia.search(query)\n",
            globals(),
        )
        try:
            wookiepedia_search = globals()["wookiepedia_search"]

            with self.assertRaises(ValueError) as ctx:
                get_callable_source(wookiepedia_search)

            self.assertIn("wookiepedia", str(ctx.exception))
            self.assertIn("not defined or imported", str(ctx.exception))
        finally:
            globals().pop("wookiepedia_search", None)

    def test_local_dependency_with_stdlib_imports(self):
        """Functions calling same-module helpers: local_dependencies populated.

        _test_wikipedia_search calls _test_search_urls ->
            imports=[], local_dependencies=['_test_search_urls']
        _test_search_urls uses urllib.parse.quote() ->
            imports=[('urllib.parse', None, None)], local_dependencies=[]

        _test_get_wikipedia_page calls _test_fetch_page ->
            imports=[], local_dependencies=['_test_fetch_page']
        _test_fetch_page uses urlopen() ->
            imports=[('urllib.request', 'urlopen', None)], local_dependencies=[]
        """
        # Wrapper functions report local dependencies, no imports
        result_search = get_callable_source(_test_wikipedia_search)
        self.assertIsNotNone(result_search)
        self.assertEqual(result_search.imports, [])
        self.assertIn("_test_search_urls", result_search.local_dependencies)

        result_page = get_callable_source(_test_get_wikipedia_page)
        self.assertIsNotNone(result_page)
        self.assertEqual(result_page.imports, [])
        self.assertIn("_test_fetch_page", result_page.local_dependencies)

        # Helper functions report stdlib imports, no local dependencies
        result_urls = get_callable_source(_test_search_urls)
        self.assertIn(ImportEntry("urllib.parse"), result_urls.imports)
        self.assertEqual(result_urls.local_dependencies, [])

        result_fetch = get_callable_source(_test_fetch_page)
        self.assertIn(ImportEntry("urllib.request", "urlopen"), result_fetch.imports)
        self.assertEqual(result_fetch.local_dependencies, [])
