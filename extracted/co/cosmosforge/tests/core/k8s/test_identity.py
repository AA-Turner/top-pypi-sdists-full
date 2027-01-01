import asyncio
import tarfile
from unittest.mock import AsyncMock

import pytest

from cosmosforge.core.k8s.environment import KubernetesEnvironment
from cosmosforge.core.k8s.isolation.identity import Identity, prepare
from cosmosforge.core.k8s.scheduling import agent_exec


def environment():
    env = object.__new__(KubernetesEnvironment)
    env.pod = "oracle"
    env.role = "agent"
    env._resolve_user = lambda user: user
    env._merge_env = lambda values: values
    env._guard = lambda args: ["guard", *args]
    env._call = AsyncMock(return_value=(0, b"", b""))
    return env


def test_prepare_uses_image_identity_and_owns_only_agent_outputs():
    env = environment()
    env._call.side_effect = [(0, b"runner:x:1234:2345::/home/runner:/bin/bash\n", b""),
                             (0, b"", b""), (0, b"", b"")]

    account = asyncio.run(prepare(env, "runner"))

    assert account == Identity("runner", 1234, 2345, "/home/runner")
    commands = [call.args[0][3:] for call in env._call.await_args_list]
    assert commands == [
        ["guard", "getent", "passwd", "runner"],
        ["guard", *account.command(), "/bin/true"],
        ["guard", "chown", "--no-dereference", "--", "1234:2345", "/logs/agent", "/logs/artifacts"],
    ]


@pytest.mark.parametrize("record", [
    b"runner:x:0:1000::/home/runner:/bin/bash\n",
    b"runner:x:1000:1000::relative:/bin/bash\n",
    b"other:x:1000:1000::/home/other:/bin/bash\n",
])
def test_prepare_rejects_invalid_account_without_running_any_task(record):
    env = environment()
    env._call.return_value = (0, record, b"")
    with pytest.raises(ValueError, match="Unable to prepare Kubernetes agent user"):
        asyncio.run(prepare(env, "runner"))
    env._call.assert_awaited_once()


def test_oracle_and_streamed_exec_drop_privileges_while_root_commands_keep_transport(monkeypatch):
    env = environment()
    env._agent_identity = Identity("runner", 1000, 1000, "/home/runner")
    launch = AsyncMock(return_value=None)  # No setsid in the task image.
    monkeypatch.setattr(agent_exec, "run", launch)
    oracle = "(/solution/solve.sh) > /logs/agent/oracle.txt 2>&1"

    asyncio.run(env.exec(oracle, env={"TEST": "some value"}, user="runner"))
    command = env._agent_identity.command()
    assert launch.await_args.kwargs["user_command"] == command
    assert env._call.await_args.args[0] == [
        "exec", "-i", "oracle", "--", "guard", *command, "/bin/bash", "-s"
    ]
    assert b"export 'TEST=some value'" in env._call.await_args.kwargs["data"]

    asyncio.run(env.exec("chmod +x /solution/solve.sh", user="root"))
    assert env._call.await_args.args[0] == ["exec", "-i", "oracle", "--", "guard", "/bin/bash", "-s"]
    with pytest.raises(ValueError, match="Docker fallback"):
        asyncio.run(env.exec("id", user="someone-else"))
    assert env._call.await_count == 2


@pytest.mark.parametrize(("target", "named_account", "under_agent"), [
    ("/solution", True, True),
    ("/solution", False, False),
    ("/tests", True, False),
])
def test_upload_preserves_private_solution_modes_under_the_oracle_account(
    tmp_path, target, named_account, under_agent,
):
    source = tmp_path / "solution"
    private = source / "private"
    private.mkdir(parents=True)
    private.chmod(0o700)
    helper = private / "helper.py"
    helper.write_text("print('private')\n")
    helper.chmod(0o600)
    solve = source / "solve.sh"
    solve.write_text("#!/bin/bash\npython /solution/private/helper.py\n")
    solve.chmod(0o6711)
    (source / "alias").symlink_to("private/helper.py")
    env = environment()
    env._agent_identity = Identity("runner", 1234, 2345, "/home/runner") if named_account else None
    entries = {}

    async def transfer(args, *, stdin=None, **_kwargs):
        if stdin is not None:
            with tarfile.open(fileobj=stdin) as archive:
                entries.update((member.name, member) for member in archive)
        return 0, b"", b""

    env._call.side_effect = transfer
    asyncio.run(env.upload_dir(source, target))

    flags = ["--same-owner", "--numeric-owner"] if under_agent else ["--no-same-owner"]
    assert env._call.await_args.args[0] == [
        "exec", "-i", "oracle", "--", "guard", "tar", *flags, "-xf", "-", "-C", target
    ]
    assert entries["private"].mode == 0o700
    assert entries["private/helper.py"].mode == 0o600
    assert entries["solve.sh"].mode == (0o711 if under_agent else 0o6711)
    assert entries["alias"].issym()
    if under_agent:
        assert {(m.uid, m.gid, m.uname, m.gname) for m in entries.values()} == {(1234, 2345, "", "")}
    else:
        assert (entries["solve.sh"].uid, entries["solve.sh"].gid) == (solve.stat().st_uid, solve.stat().st_gid)
