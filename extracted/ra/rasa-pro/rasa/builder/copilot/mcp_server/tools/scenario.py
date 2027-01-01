"""Scenario YAML loading and parsing for the eval suite."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, cast

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic import ValidationError as PydanticValidationError
from ruamel.yaml import YAMLError
from ruamel.yaml.constructor import DuplicateKeyError

from rasa.builder.copilot.mcp_server.tools.eval_errors import EvalScenarioError
from rasa.builder.copilot.mcp_server.tools.expected_tools import (
    ExpectedTool,
    ExpectedToolGroup,
    parse_expected_tools,
)
from rasa.e2e_test.constants import EVAL_CONFTEST_DIR
from rasa.shared.constants import ASSERTIONS_SCHEMA_EXTENSIONS_FILE
from rasa.shared.exceptions import YamlSyntaxException
from rasa.shared.project_structure import has_mantle_project_layout
from rasa.shared.utils.yaml import (
    YamlValidationException,
    read_schema_file,
    read_yaml,
    validate_yaml_content_using_schema,
)

_SCENARIO_KEY = "scenario"
_SCENARIO_SCHEMA = "builder/copilot/mcp_server/schema/scenario_schema.yml"
_SLOT_ASSERTION_KEYS = frozenset({"slot_was_set", "slot_was_not_set"})

ScenarioType = Literal[
    "happy_path",
    "sad_path",
    "edge_case",
    "ambiguity",
    "out_of_scope",
    "escalation",
    "adversarial",
]


# Maps Rasa slot type names to a predicate that returns True for compatible values.
# `any` and unknown types are not checked. None is always valid (slot stays unset).
_SLOT_TYPE_VALIDATORS: Dict[str, Callable[[Any], bool]] = {
    "text": lambda v: isinstance(v, str),
    "bool": lambda v: isinstance(v, bool),
    "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "categorical": lambda v: isinstance(v, str),
    "strict_categorical": lambda v: isinstance(v, str),
    "list": lambda v: isinstance(v, list),
}


class ScenarioSetup(BaseModel):
    """Initial state to inject before the simulation starts.

    Mantle projects use `initial_memory`; CALM projects use `initial_slots`.
    `check_setup_key_for_engine` enforces which key a project may use.
    """

    initial_slots: Dict[str, Any] = Field(default_factory=dict)
    initial_memory: Dict[str, Any] = Field(default_factory=dict)

    # Judged by content, not by which keys were written: `model_dump()` writes
    # both keys, so a presence check would reject a scenario rebuilt from its
    # own dump.
    @model_validator(mode="after")
    def _reject_both_keys(self) -> "ScenarioSetup":
        if self.initial_slots and self.initial_memory:
            raise ValueError(
                "Set either setup.initial_slots or setup.initial_memory, not both."
            )
        return self

    @property
    def starting_values(self) -> Dict[str, Any]:
        """Return the starting values from whichever key holds them."""
        return self.initial_memory or self.initial_slots


def check_setup_key_for_engine(setup: ScenarioSetup, *, is_mantle: bool) -> None:
    """Raise when `setup` uses the key that belongs to the other engine.

    Presence of the key is what is checked, so an empty mapping is still an error.

    Args:
        setup: The parsed scenario setup.
        is_mantle: Whether the scenario's project is a Mantle project.

    Raises:
        EvalScenarioError: If a Mantle project sets `initial_slots`, or a CALM
            project sets `initial_memory`.
    """
    if is_mantle and "initial_slots" in setup.model_fields_set:
        raise EvalScenarioError(
            "`setup.initial_slots` is not supported in Mantle projects. "
            "Use `setup.initial_memory`."
        )
    if not is_mantle and "initial_memory" in setup.model_fields_set:
        raise EvalScenarioError(
            "`setup.initial_memory` is only supported in Mantle projects. "
            "Use `setup.initial_slots` in a CALM project."
        )


def _scenario_project_root(scenario_path: Path) -> Optional[Path]:
    """Return the project folder above the scenario's `eval/` folder, if any."""
    for parent in scenario_path.parents:
        if parent.name == EVAL_CONFTEST_DIR:
            return parent.parent
    return None


class ScenarioGoals(BaseModel):
    """Deterministic assertions and LLM-evaluated criteria for a scenario."""

    assertions: List[Dict[str, Any]] = Field(default_factory=list)
    criteria: List[str] = Field(default_factory=list)
    expected_tools: List[ExpectedTool | ExpectedToolGroup] = Field(default_factory=list)

    @field_validator("expected_tools", mode="before")
    @classmethod
    def _parse_expected_tools(
        cls, value: Any
    ) -> List[ExpectedTool | ExpectedToolGroup]:
        return parse_expected_tools(value)


class Scenario(BaseModel):
    """Parsed and validated representation of a scenario YAML."""

    name: str
    description: Optional[str] = None
    simulation_context: str
    type: Optional[ScenarioType] = None
    setup: ScenarioSetup = Field(default_factory=ScenarioSetup)
    goals: ScenarioGoals = Field(default_factory=ScenarioGoals)
    slug: str = ""


def _validate_scenario_yaml(raw: Any, path: Path) -> None:
    """Run pykwalify schema validation on the raw parsed scenario YAML."""
    schema = cast(Dict[str, Any], read_schema_file(_SCENARIO_SCHEMA))
    extensions = [str(files("rasa").joinpath(ASSERTIONS_SCHEMA_EXTENSIONS_FILE))]
    try:
        validate_yaml_content_using_schema(raw, schema, schema_extensions=extensions)
    except YamlValidationException as exc:
        raise EvalScenarioError(f"Invalid scenario in '{path}':\n{exc}") from exc


def parse_scenario_yaml(content: str, expand_env_vars: bool = True) -> Any:
    """Parse scenario YAML text the way `parse_raw_yaml` does.

    `parse_raw_yaml` always replaces `${VAR}` with its value, so this adds the
    option to keep it as literal text.

    Raises:
        YamlSyntaxException: If the content is not valid YAML.
        RasaException: If `expand_env_vars` is True and a variable is not set.
    """
    try:
        return read_yaml(
            content, reader_type=["safe", "rt"], expand_env_vars=expand_env_vars
        )
    except (YAMLError, DuplicateKeyError) as exc:
        raise YamlSyntaxException(underlying_yaml_exception=exc) from exc


def load_scenario(path: Path, expand_env_vars: bool = True) -> Scenario:
    """Load and validate a scenario YAML file.

    Args:
        path: Absolute path to the scenario YAML file.
        expand_env_vars: Whether to replace `${VAR}` with its value from the
            environment. When False, `${VAR}` is kept as literal text.

    Returns:
        Validated Scenario.

    Raises:
        EvalScenarioError: If the file is missing, unparseable, has missing
            or invalid fields, or uses the starting-values key of the other
            engine (``initial_slots`` in a Mantle project, ``initial_memory``
            in a CALM project).
    """
    if not path.is_file():
        raise EvalScenarioError(f"Scenario file not found: '{path}'.")

    try:
        raw: Any = parse_scenario_yaml(
            path.read_text(encoding="utf-8"), expand_env_vars=expand_env_vars
        )
    except Exception as exc:
        raise EvalScenarioError(f"Could not parse '{path}': {exc}") from exc

    _validate_scenario_yaml(raw, path)

    try:
        scenario = Scenario.model_validate(raw[_SCENARIO_KEY])
    except PydanticValidationError as exc:
        raise EvalScenarioError(f"Invalid scenario in '{path}':\n{exc}") from exc

    project_root = _scenario_project_root(path)
    if project_root is not None:
        check_setup_key_for_engine(
            scenario.setup, is_mantle=has_mantle_project_layout(project_root)
        )
    return scenario.model_copy(update={"slug": path.stem})


def _slot_names_from_refs(slot_refs: List[Any]) -> List[str]:
    return [ref["name"] for ref in slot_refs if isinstance(ref, dict) and "name" in ref]


def _slot_names_from_sequencing(steps: List[Any]) -> List[str]:
    return [
        step["slot_was_set"]
        for step in steps
        if isinstance(step, dict)
        and "slot_was_set" in step
        and isinstance(step["slot_was_set"], str)
    ]


def get_assertion_slot_names(assertions: List[Dict[str, Any]]) -> List[str]:
    """Return unique slot names from slot_was_set/slot_was_not_set assertions.

    Covers both top-level assertions (value is a list of {name: ...} dicts) and
    slot references inside sequencing steps (value is a plain slot-name string).
    """
    slot_names: List[str] = []
    for assertion_dict in assertions:
        # Schema enforces single-key assertion dicts; first key is the only key.
        key = next(iter(assertion_dict), None)
        if key in _SLOT_ASSERTION_KEYS:
            slot_names.extend(_slot_names_from_refs(assertion_dict[key] or []))
        elif key == "sequencing":
            slot_names.extend(_slot_names_from_sequencing(assertion_dict[key] or []))
    return list(dict.fromkeys(slot_names))


def get_assertion_slot_values(assertions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return slot name → asserted value for slot assertions that specify a value."""
    values: Dict[str, Any] = {}
    for assertion_dict in assertions:
        key = next(iter(assertion_dict), None)
        if key in _SLOT_ASSERTION_KEYS:
            for slot_ref in assertion_dict[key] or []:
                if (
                    isinstance(slot_ref, dict)
                    and "name" in slot_ref
                    and "value" in slot_ref
                ):
                    values[slot_ref["name"]] = slot_ref["value"]
    return values


def check_slot_type_compatibility(
    slot_name: str, value: Any, slot_type: str
) -> Optional[str]:
    """Return an error message if value is incompatible with slot_type, else None.

    None values are always valid (slot stays unset). Unknown slot types are skipped.
    """
    if value is None:
        return None
    validator = _SLOT_TYPE_VALIDATORS.get(slot_type)
    if validator is None:
        return None
    if not validator(value):
        return (
            f"Slot '{slot_name}' has type '{slot_type}' but "
            f"initial value {value!r} is incompatible."
        )
    return None
