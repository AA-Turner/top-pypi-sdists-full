import importlib
from types import ModuleType
from typing import Any

import pytest

from mistralai.workflows.plugins.triggers import github, linear, lucca, notion, slack

# The models live in mistralai-webhook-events; the plugin's `models` modules re-export them.
_MODELS = ["github", "github_summaries", "linear", "linear_summaries", "lucca", "notion", "slack", "trigger_event"]
_PROVIDERS = ["github", "linear", "lucca", "notion", "slack"]


def _exported(module: ModuleType) -> dict[str, Any]:
    # What `from module import *` gives: `__all__` when the module has one, else every public name.
    names = getattr(module, "__all__", [name for name in vars(module) if not name.startswith("_")])
    return {name: getattr(module, name) for name in names}


class TestReExports:
    @pytest.mark.parametrize("name", _MODELS)
    def test_the_plugin_path_gives_the_package_objects(self, name: str) -> None:
        package = importlib.import_module(f"mistralai.webhook_events.{name}")
        plugin = importlib.import_module(f"mistralai.workflows.plugins.triggers.models.{name}")

        names = _exported(package)
        assert names
        assert {key: vars(plugin).get(key) for key in names} == names

    @pytest.mark.parametrize("provider", _PROVIDERS)
    def test_provider_module_names_are_kept(self, provider: str) -> None:
        # `Subscriber` reads the provider from the last part of an event class's module.
        module = importlib.import_module(f"mistralai.workflows.plugins.triggers.{provider}")

        assert module.Event.__module__ == f"mistralai.webhook_events.{provider}"


class TestProviderModules:
    @pytest.mark.parametrize("module", [github, linear, lucca, notion, slack])
    def test_expose_every_model(self, module: Any) -> None:
        models_module = importlib.import_module(
            f"mistralai.workflows.plugins.triggers.models.{module.__name__.rsplit('.', 1)[1]}"
        )
        classes = {
            name: value
            for name, value in vars(models_module).items()
            if isinstance(value, type) and not name.startswith("_")
        }

        assert classes
        assert all(getattr(module, name) is value for name, value in classes.items())
