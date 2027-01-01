"""List an agent project's eval scenarios the way `evaluate_agent` loads them."""

from pathlib import Path
from typing import Optional

from rasa.builder.copilot.mcp_server.tools.scenario import (
    Scenario,
    load_scenario,
    parse_scenario_yaml,
)
from rasa.builder.models import EvalScenarioInfo, EvalScenariosResponse
from rasa.builder.project_generator.project_utils import (
    is_restricted_path,
    strip_project_folder,
)
from rasa.e2e_test.constants import EVAL_CONFTEST_DIR
from rasa.shared.exceptions import RasaException

EVAL_SCENARIOS_DIR = f"{EVAL_CONFTEST_DIR}/scenarios"
SCENARIO_SUFFIXES = (".yml", ".yaml")


def list_eval_scenarios(project_folder: Path) -> EvalScenariosResponse:
    """List every scenario file under `eval/scenarios/`, nested folders included.

    Each file is validated with the same loader `evaluate_agent` uses, but
    `${VAR}` is kept as literal text so values from the server's environment
    never reach the client. A scenario therefore has an `error` exactly when it
    would fail there, except that a `${VAR}` in `type` is reported as an
    invalid type.

    Args:
        project_folder: The agent project folder (parent of `eval/`).

    Returns:
        One entry per scenario file, sorted by path.
    """
    scenarios_root = project_folder / EVAL_SCENARIOS_DIR
    if not scenarios_root.is_dir():
        return EvalScenariosResponse(scenarios=[])

    scenarios = [
        _scenario_info(project_folder, file)
        for file in sorted(scenarios_root.rglob("*"))
        if file.is_file()
        and file.suffix in SCENARIO_SUFFIXES
        and not is_restricted_path(project_folder, file)
    ]
    return EvalScenariosResponse(scenarios=scenarios)


def _scenario_info(project_folder: Path, file: Path) -> EvalScenarioInfo:
    content: Optional[str]
    try:
        content = file.read_text(encoding="utf-8")
    except Exception:
        content = None

    scenario: Optional[Scenario] = None
    error: Optional[str] = None
    try:
        scenario = load_scenario(file, expand_env_vars=False)
    except Exception as exc:
        error = strip_project_folder(str(exc), project_folder)

    if scenario is not None and content is not None:
        try:
            # The parsed values are discarded: this only checks that every
            # variable is set, because `evaluate_agent` fails otherwise.
            parse_scenario_yaml(content)
        except RasaException as exc:
            scenario = None
            error = strip_project_folder(
                f"Could not parse '{file}': {exc}", project_folder
            )

    path = file.relative_to(project_folder).as_posix()
    if scenario is None:
        return EvalScenarioInfo(slug=file.stem, path=path, error=error, content=content)

    return EvalScenarioInfo(
        slug=file.stem,
        path=path,
        name=scenario.name,
        description=scenario.description,
        type=scenario.type,
        simulation_context=scenario.simulation_context,
        criteria=scenario.goals.criteria,
        initial_slots=scenario.setup.starting_values,
        assertions=scenario.goals.assertions,
        expected_tools=scenario.goals.expected_tools,
        error=error,
        content=content,
    )
