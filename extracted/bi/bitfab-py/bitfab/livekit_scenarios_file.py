from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    yaml = None

YAML_SUFFIXES = (".yaml", ".yml")


def is_yaml_path(path: str) -> bool:
    return Path(path).suffix.lower() in YAML_SUFFIXES


def read_livekit_scenarios(raw: str, path: str) -> list[dict[str, Any]]:
    if yaml is None:
        raise ValueError(
            f"Reading {path!r} needs PyYAML, which livekit-agents installs. "
            "Install bitfab[livekit], or pip install pyyaml."
        )
    document = yaml.safe_load(raw)
    if not isinstance(document, Mapping) or not isinstance(
        document.get("scenarios"), list
    ):
        raise ValueError(
            f"{path!r} is not a LiveKit scenarios file: it needs a top-level "
            '"scenarios" list, as lk agent simulate reads.'
        )
    if not document["scenarios"]:
        raise ValueError(f"{path!r} has no scenarios.")
    file_id = str(document.get("id") or Path(path).name)
    return [
        _seed_case(index, scenario, file_id, path)
        for index, scenario in enumerate(document["scenarios"])
    ]


def _seed_case(index: int, scenario: Any, file_id: str, path: str) -> dict[str, Any]:
    if not isinstance(scenario, Mapping):
        raise ValueError(f"Scenario {index} of {path!r} must be a mapping.")
    label = _text(scenario.get("label"))
    instructions = _text(scenario.get("instructions"))
    if not instructions:
        raise ValueError(
            f"Scenario {index} of {path!r} has no instructions, so the simulated "
            "person would have nothing to do."
        )
    scenario_id = _text(scenario.get("id"))
    if not scenario_id and not label:
        raise ValueError(
            f"Scenario {index} of {path!r} has neither an id nor a label, so "
            "seeding it again could not find the same scenario. Give it an id."
        )
    expectations = _text(scenario.get("agent_expectations"))
    case: dict[str, Any] = {
        "externalId": scenario_id or f"{file_id}#{label}",
        "description": expectations or label or instructions.splitlines()[0],
        "input": [dict(scenario)],
    }
    if label:
        case["name"] = label
    return case


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""
