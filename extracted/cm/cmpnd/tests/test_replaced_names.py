"""Former top-level functions raise when called, and name the call that replaces them.

A deployment runs a named program, and a client says which account owns it. Most old
names now have a ``cmpnd.Client`` method, and ``deploy_bundle`` has the ``cmpnd deploy``
command. Each old name still resolves, so code that calls it reads its replacement, but
no old name is in ``cmpnd.__all__`` and none makes a network call.
"""

from __future__ import annotations

import pytest

import cmpnd

MOVED = {
    "deploy": r"cmpnd\.Client\(\)\.deploy_program\(program\)",
    "deploy_bundle": r"`cmpnd deploy SOURCE PROGRAM_NAME`",
    "execute": r"cmpnd\.Client\(\)\.run_deployment\(deployment, \*\*inputs\), where entrypoint= replaces program_name=",
    "deployment_run_id": r"cmpnd\.Client\(\)\.deployment_run_id\(result\)",
    "submit_deployment_run": r"cmpnd\.Client\(\)\.submit_deployment_run\(deployment, inputs\)",
    "list_deployment_runs": r"cmpnd\.Client\(\)\.list_deployment_runs\(deployment\)",
    "get_deployment_run": r"cmpnd\.Client\(\)\.get_deployment_run\(run_id\)",
    "get_deployment_run_result": r"cmpnd\.Client\(\)\.get_deployment_run_result\(run_id\)",
    "wait_deployment_run": r"cmpnd\.Client\(\)\.wait_deployment_run\(run_id\)",
    "optimize": r"deploy_program\(program\), then .*cmpnd\.Client\(\)\.optimize_deployment\(deployment",
}


@pytest.mark.parametrize(("name", "replacement"), MOVED.items())
def test_calling_a_moved_name_raises_and_names_its_replacement(name, replacement):
    with pytest.raises(TypeError, match=rf"cmpnd\.{name}\(\) is no longer available: .*{replacement}"):
        getattr(cmpnd, name)()


@pytest.mark.parametrize("name", MOVED)
def test_a_moved_name_still_imports(name):
    namespace: dict[str, object] = {}
    exec(f"from cmpnd import {name}", namespace)  # noqa: S102 — the import form a caller writes
    with pytest.raises(TypeError, match="cmpnd.Client"):
        namespace[name]()


@pytest.mark.parametrize("name", MOVED)
def test_a_moved_name_is_not_public(name):
    assert name not in cmpnd.__all__


def test_a_moved_name_refuses_with_any_arguments():
    with pytest.raises(TypeError, match="deploy_program"):
        cmpnd.deploy(object(), metric=None, timeout=1)


def test_an_unknown_name_is_still_an_attribute_error():
    with pytest.raises(AttributeError):
        cmpnd.no_such_name  # noqa: B018 — the attribute read is the test


@pytest.mark.parametrize(
    "method",
    [
        "deploy_program",
        "run_deployment",
        "deployment_run_id",
        "submit_deployment_run",
        "list_deployment_runs",
        "get_deployment_run",
        "get_deployment_run_result",
        "wait_deployment_run",
        "optimize_deployment",
        "optimize_program",
    ],
)
def test_the_client_has_each_replacement(method):
    assert callable(getattr(cmpnd.Client, method))


def test_a_deployed_program_stays_public():
    assert "DeployedProgram" in cmpnd.__all__


def test_the_clients_local_optimization_was_renamed_and_takes_the_program_first():
    client = cmpnd.Client(api_key="ct_test", endpoint="http://serve.test")
    with pytest.raises(
        TypeError,
        match=r"run_optimization\(\) is no longer available: use .*optimize_program\(program, optimizer",
    ):
        client.run_optimization(object(), object(), trainset=[])
