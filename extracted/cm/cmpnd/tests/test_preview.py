"""``cmpnd.preview`` is the only home of the preview APIs."""

import subprocess
import sys
import typing

import pytest

import cmpnd
from cmpnd import preview

PREVIEW_NAMES = ("Durable", "Error", "Route", "Selection", "asset", "history", "latest")


def test_preview_module_states_its_terms():
    doc = preview.__doc__ or ""
    assert "preview" in doc
    assert "unstable" in doc
    assert "organizations that have the preview enabled" in doc
    assert sorted(preview.__all__) == sorted(PREVIEW_NAMES)


@pytest.mark.parametrize("name", PREVIEW_NAMES)
def test_top_level_cmpnd_keeps_no_alias(name):
    assert name not in cmpnd.__all__
    with pytest.raises(AttributeError):
        getattr(cmpnd, name)


def test_public_signatures_name_the_public_selection():
    assert typing.get_type_hints(preview.latest)["return"] is preview.Selection
    assert typing.get_type_hints(preview.history)["return"] is preview.Selection
    assert preview.Selection in typing.get_args(typing.get_type_hints(preview.Route.get)["fn"])


def test_routes_serialize_their_selection():
    assert preview.Route.get("/", preview.latest("page"))._manifest() == {
        "method": "GET",
        "path": "/",
        "output": "page",
        "selector": "latest",
    }
    with pytest.raises(TypeError):
        preview.Route("GET", "/", "page")
    with pytest.raises(TypeError):
        preview.Route.post("/", preview.latest("page"))
    with pytest.raises(ValueError):
        preview.asset("../index.html")


class Reply(typing.TypedDict):
    page: typing.Annotated[str, preview.Durable]
    summary: typing.NotRequired[typing.Annotated[str, preview.Durable]]
    answer: str


def test_callable_manifest_uses_the_bound_signature():
    class Report:
        def render(self, question: str, *, count: int = 2) -> Reply | preview.Error:
            return Reply(page=question * count, answer=question)

    render = Report().render
    route = preview.Route.post("/ask", render)
    assert route.handler is render
    assert route._manifest() == {
        "method": "POST",
        "path": "/ask",
        "callable": True,
        "inputs": ["question", "count"],
        "required": ["question"],
        "durable": ["page", "summary"],
    }


@pytest.mark.parametrize("fn", [lambda value, /: value, lambda *args: args, lambda **kwargs: kwargs])
def test_routes_require_named_parameters(fn):
    with pytest.raises(TypeError):
        preview.Route.get("/", fn)._manifest()


def test_error_body_defaults_only_when_omitted():
    error = preview.Error(404)
    assert (error.status, error.body) == (404, {"error": "Not Found"})
    for body in [None, False, "", [], {"code": "invalid"}]:
        assert preview.Error(422, body).body is body
    for status in [399, 600, 400.5]:
        with pytest.raises(ValueError):
            preview.Error(status)


def test_importing_preview_loads_no_dspy():
    code = "import sys, cmpnd.preview; sys.exit('dspy' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
