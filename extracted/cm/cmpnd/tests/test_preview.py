"""``cmpnd.preview`` is the only home of the preview APIs."""

import subprocess
import sys
import typing

import pytest

import cmpnd
from cmpnd import preview

PREVIEW_NAMES = ("Durable", "Route", "Selection", "history", "latest")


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
    assert typing.get_type_hints(preview.Route.get)["output"] is preview.Selection


def test_routes_serialize_their_selection():
    assert preview.Route.get("/", output=preview.latest("page"))._manifest() == {
        "method": "GET",
        "path": "/",
        "output": "page",
        "selector": "latest",
    }
    with pytest.raises(TypeError, match=r"cmpnd\.preview\.latest"):
        preview.Route("GET", "/", "page")


def test_importing_preview_loads_no_dspy():
    code = "import sys, cmpnd.preview; sys.exit('dspy' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
