"""The client states one DSPy version: its trace label, the live-module bundle and the
authored-source bundle all read it through ``labels.installed_dspy_version``.

A release's ``dspy.__version__`` can lag the release it ships in (the 3.5.0 tag's reads
"3.4.1"), and serve chooses a deployment's kernel line from what a bundle states, so
each reader prefers the installed distribution's metadata.
"""

from __future__ import annotations

import importlib.metadata

import dspy
import pytest

from cmpnd import authored, labels, packaging


@pytest.fixture
def lagging_module_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """DSPy 3.5.0 installed, its module reading 3.4.1, and no label cached yet."""
    real_version = importlib.metadata.version
    monkeypatch.setattr(dspy, "__version__", "3.4.1")
    monkeypatch.setattr(importlib.metadata, "version", lambda name: "3.5.0" if name == "dspy" else real_version(name))
    monkeypatch.setattr(labels, "_versions", {})


@pytest.mark.usefixtures("lagging_module_version")
def test_the_dspy_label_reads_the_installed_release():
    assert labels.dspy_version() == "3.5.0"


@pytest.mark.usefixtures("lagging_module_version")
def test_every_client_reader_states_the_same_dspy():
    assert labels.dspy_version() == "3.5.0"
    assert packaging.manifest_dependency_versions()["dspy"] == "3.5.0"
    assert authored._dependency_versions()["dspy"] == "3.5.0"


def test_a_dspy_with_no_metadata_falls_back_to_its_module_version(monkeypatch: pytest.MonkeyPatch):
    def missing(name: str) -> str:
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(dspy, "__version__", "3.4.1")
    monkeypatch.setattr(importlib.metadata, "version", missing)
    monkeypatch.setattr(labels, "_versions", {})
    assert labels.dspy_version() == "3.4.1"
    assert authored._dependency_versions()["dspy"] == "3.4.1"
