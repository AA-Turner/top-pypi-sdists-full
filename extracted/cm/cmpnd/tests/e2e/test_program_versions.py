"""E2E: a program's versions and tags, run by address, against a live stack.

Two deploys of one program make two versions. The first becomes the default tag
``main``, and the second waits until a move promotes it. A run by ``name``,
``name:tag`` and ``name@d_…`` records the version it ran, and the tag log holds
what a revert needs.
"""

from __future__ import annotations

from typing import Any

import dspy
import pytest

import cmpnd
from cmpnd import _http, configuration, versions
from tests.e2e.helpers import named_program, platform_client

pytestmark = pytest.mark.e2e


def _api() -> _http.ApiClient:
    config = configuration.require_config()
    return _http.ApiClient(config.api_key, config.endpoint)


def _ran(client: cmpnd.Client, target: Any) -> str:
    """The version a run of ``target`` ran, as serve recorded it."""
    result = client.run_deployment(target, question="What is 2+2?")
    run_id = client.deployment_run_id(result)
    assert run_id is not None
    return str(client.get_deployment_run(run_id)["deployment_id"])


def _move(program: str, tag: str, version: str, **expect: Any) -> dict[str, Any]:
    return _api().put(f"/api/v1/programs/{program}/tags/{tag}", json={"deployment_id": version, **expect})


def test_deploy_promote_run_by_address_and_revert() -> None:
    client = platform_client()
    program = named_program("versions-e2e", dspy.Predict("question -> answer"))
    first = client.deploy_program(program, timeout=180).deployment_id
    second = client.deploy_program(program, timeout=180).deployment_id
    program_id = versions.program_id(_api(), program.name)

    # The first version became the default. The second deploy moved nothing.
    tags = versions.tags(_api(), program_id)
    assert [(t["name"], t["deployment_id"], t["is_default"]) for t in tags] == [("main", first, True)]
    assert _ran(client, cmpnd.ProgramAddress.parse(program.name)) == first

    # Promote the second version, comparing against the version read first.
    _move(program_id, "main", second, expected_deployment_id=first)
    _move(program_id, "canary", first, expect_absent=True)
    assert _ran(client, cmpnd.ProgramAddress.parse(program.name)) == second
    assert _ran(client, cmpnd.ProgramAddress.parse(f"{program.name}:canary")) == first
    assert _ran(client, cmpnd.ProgramAddress.parse(f"{program.name}@{first}")) == first

    # A stale expectation fails and names the version the tag holds now.
    with pytest.raises(_http.ApiError) as caught:
        _move(program_id, "main", first, expected_deployment_id=first)
    assert caught.value.error_code == "tag_moved"
    assert caught.value.detail["current_deployment_id"] == second

    # An unknown tag never falls back to the default, and says how to fix it.
    with pytest.raises(cmpnd.RunRefused) as refused:
        client.run_deployment(cmpnd.ProgramAddress.parse(f"{program.name}:nightly"), question="What is 2+2?")
    assert refused.value.error_code == "unknown_tag"
    assert refused.value.remedy is not None and refused.value.remedy.steps

    # Revert by reading the log: the newest move of main says what it replaced.
    log = _api().get(f"/api/v1/programs/{program_id}/tag-log", params={"tag": "main"})["entries"]
    assert log[0]["to_deployment_id"] == second and log[0]["from_deployment_id"] == first
    _move(program_id, "main", log[0]["from_deployment_id"], expected_deployment_id=second)
    assert _ran(client, cmpnd.ProgramAddress.parse(program.name)) == first
