"""Fixtures: Routines"""

import json
import subprocess
from collections.abc import Generator
from pathlib import Path

import pytest
from standardbots import StandardBotsRobot
from standardbots.auto_generated import models

SAMPLE_ROUTINE_NAME = "Test Public API"
SAMPLE_ROUTINE_JSON = Path(__file__).parent / "test_publicapi_routine.json"


def _find_routine(client_live: StandardBotsRobot) -> models.Routine | None:
    """Search for a routine by name using the public API."""
    limit = 100
    offset = 0
    for _ in range(100):
        with client_live.connection():
            res = client_live.routine_editor.routines.list(
                limit=limit, offset=offset
            )
        data = res.ok()
        if len(data.items) == 0:
            break
        for r in data.items:
            if r.name == SAMPLE_ROUTINE_NAME:
                return r
        offset += limit
    return None


def _run_psql(sql: str) -> None:
    """Execute a SQL statement against the postgres-bot container."""
    subprocess.run(
        [
            "docker",
            "exec",
            "postgres-bot",
            "psql",
            "-U",
            "sb",
            "-d",
            "sb",
            "-c",
            sql,
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def _create_routine_via_db() -> None:
    """Insert the sample routine and supporting data into PostgreSQL.

    Creates:
    - The routine itself in the `routines` table
    - A global space in `global_space` (needed by test_include_globals)
    - A global variable `test_public_api_global` in `global_variables`
      (needed by test_play_stopped_routine and test_basic variable tests)

    Uses dollar-quoting to safely embed JSON without escaping issues.
    """
    routine_data = json.loads(SAMPLE_ROUTINE_JSON.read_text())
    routine = routine_data["routine"]

    space = json.dumps(routine.get("space", []))
    steps = json.dumps(routine.get("steps", []))
    step_configurations = json.dumps(routine.get("stepConfigurations", {}))
    environment_variables = json.dumps(routine.get("environmentVariables", []))
    motion_planner = routine.get("motionPlanner", "ROS1")

    # 1. Insert the routine
    routine_sql = (
        "INSERT INTO routines "
        '(id, name, description, "createdByID", space, steps, '
        '"stepConfigurations", "environmentVariables", '
        '"motionPlanner", "createdAt", "updatedAt") '
        "VALUES ("
        "  'routine_test_public_api',"
        f"  $name${SAMPLE_ROUTINE_NAME}$name$,"
        "  'Auto-created by integration test fixture',"
        "  'test-fixture',"
        f"  $space${space}$space$::jsonb,"
        f"  $steps${steps}$steps$::jsonb,"
        f"  $stepcfg${step_configurations}$stepcfg$::jsonb,"
        f"  $envvars${environment_variables}$envvars$::jsonb,"
        f"  $mp${motion_planner}$mp$,"
        "  NOW(),"
        "  NOW()"
        ") "
        "ON CONFLICT (id) DO NOTHING;"
    )
    _run_psql(routine_sql)

    # 2. Insert a global space (singlePosition type, reusing first space item)
    global_space_item = json.dumps(
        {
            "description": "Global space for integration tests",
            "id": "global_space_test_public_api",
            "kind": "singlePosition",
            "name": "Test Global Space",
            "positions": [
                {
                    "jointAngles": [0, 0, 0, 0, 0, 0],
                    "pose": {
                        "w": 1,
                        "i": 0,
                        "j": 0,
                        "k": 0,
                        "x": 0,
                        "y": 0,
                        "z": 0,
                    },
                    "tcpOption": "wrist",
                }
            ],
            "global": True,
        }
    )
    global_space_sql = (
        'INSERT INTO global_space (id, "spaceItem", created, updated) '
        "VALUES ("
        "  'global_space_test_public_api',"
        f"  $gs${global_space_item}$gs$::jsonb,"
        "  NOW(),"
        "  NOW()"
        ") "
        "ON CONFLICT (id) DO NOTHING;"
    )
    _run_psql(global_space_sql)

    # 3. Insert the test_public_api_global variable
    global_var_item = json.dumps(
        {
            "id": "global_var_test_public_api",
            "name": "test_public_api_global",
            "initialValue": {"kind": "JavaScript", "expression": "0"},
            "isGlobal": True,
            "persistent": False,
        }
    )
    global_var_sql = (
        'INSERT INTO global_variables (id, "globalVariableItem", created, updated) '
        "VALUES ("
        "  'global_var_test_public_api',"
        f"  $gv${global_var_item}$gv$::jsonb,"
        "  NOW(),"
        "  NOW()"
        ") "
        "ON CONFLICT (id) DO NOTHING;"
    )
    _run_psql(global_var_sql)


@pytest.fixture(scope="session")
def routine_sample(client_live: StandardBotsRobot) -> models.Routine:
    """Fixture: Get a sample routine, creating it if it doesn't exist.

    Relies on `StandardBotsRobot#routine_editor#routines#list`
    """
    try:
        routine = _find_routine(client_live)
    except Exception as e:
        raise ValueError("Failed to fetch a sample routine.") from e

    if routine is not None:
        return routine

    # Routine doesn't exist — create it via direct DB insert
    try:
        _create_routine_via_db()
    except Exception as e:
        raise ValueError(
            f"Failed to create routine '{SAMPLE_ROUTINE_NAME}' via database. "
            f"Ensure postgres-bot Docker container is running. Error: {e}"
        ) from e

    # Fetch the newly created routine
    try:
        routine = _find_routine(client_live)
    except Exception as e:
        raise ValueError("Failed to fetch routine after creation.") from e

    if routine is None:
        raise ValueError(
            f"Routine '{SAMPLE_ROUTINE_NAME}' was inserted into the database "
            f"but could not be found via the API. Check feathers-bot logs."
        )

    return routine


@pytest.fixture(scope="session")
def routine_sample_id(routine_sample: models.Routine) -> str:
    """Fixture: ID of sample routine"""
    return routine_sample.id


@pytest.fixture()
def routine_running_live_fixt(
    unbrake_robot_fixt: None, routine_sample_id: str, client_live: StandardBotsRobot
) -> Generator[None, None, None]:
    """Fixture: Running routine while running the test. Plays a routine, yields then stops at end"""
    with client_live.connection():
        res = client_live.routine_editor.routines.play(
            routine_id=routine_sample_id, body=models.PlayRoutineRequest()
        )
        assert not res.isNotOk()
        assert res.status == 200
        assert res.data.status == models.RobotStatusEnum.RoutineRunning

    try:
        yield
    finally:
        with client_live.connection():
            res = client_live.routine_editor.routines.stop()
            assert not res.isNotOk()
