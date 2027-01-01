import json

from cosmosforge import config
from cosmosforge.core.k8s import cluster
from cosmosforge.server.execution import routing
from cosmosforge.server.queue import limits, sqlite_queue


def test_routes_only_incompatible_tasks_before_claim(tmp_path, monkeypatch):
    monkeypatch.setattr(
        cluster,
        "settings",
        lambda: {"docker_fallback": True, "container_limits": {"memory_mb": 8192}},
    )
    monkeypatch.setattr(
        routing.store, "find_task_payload", lambda owner, task: tmp_path / task
    )
    monkeypatch.setattr(
        "cosmosforge.core.k8s.rollout_network.network_fallback_reason",
        lambda task, **kwargs: None,
    )
    names = ["fits", "large", "compose", "large-verifier"]
    for name in names:
        directory = tmp_path / name
        (directory / "environment").mkdir(parents=True)
        text = f"[environment]\nmemory_mb = {16384 if name == 'large' else 8192}\n"
        if name == "large-verifier":
            text += "[verifier.environment]\nmemory_mb = 12288\n"
        (directory / "task.toml").write_text(text)
    (tmp_path / "compose/environment/docker-compose.yaml").write_text("services: {}")

    plan = routing.backend_plan("alice", names, True)
    assert plan["backend"] == "mixed"
    assert plan["task_backends"]["fits"] == {"backend": "k8s"}
    for name in names[1:]:
        assert plan["task_backends"][name]["backend"] == "docker"
        assert plan["task_backends"][name]["fallback_reason"]
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path / "server")
    sqlite_queue.submit(
        "run",
        "alice",
        names,
        "rollout",
        {"k8s": True, "task_backends": plan["task_backends"]},
    )
    with sqlite_queue._connect() as db:
        rows = db.execute(
            "SELECT settings, ordinal FROM jobs ORDER BY ordinal"
        ).fetchall()
    assert [json.loads(row["settings"])["k8s"] for row in rows] == [
        True,
        False,
        False,
        False,
    ]
    assert [row["ordinal"] for row in rows] == [0, 1, 2, 3]
    for row in rows:
        assert "task_backends" not in json.loads(row["settings"])


def test_routing_is_opt_in(monkeypatch):
    monkeypatch.setattr(cluster, "settings", dict)
    assert routing.backend_plan("alice", ["task"], True) == {"backend": "k8s"}
    assert routing.backend_plan("alice", ["task"], False) == {}
    assert limits.task_settings({"n": 1}, "task") == {"n": 1}


def test_shared_review_images_only_inherit_rubric_agent_resources(tmp_path, monkeypatch):
    monkeypatch.setattr(cluster, "review_settings", lambda: {
        "docker_fallback": True, "container_limits": {"cpus": 4, "memory_mb": 16384}})
    monkeypatch.setattr(routing.store, "find_task_payload", lambda owner, name: tmp_path / name)
    names = ["fits", "large"]
    for name in names:
        root = tmp_path / name
        (root / "environment").mkdir(parents=True)
        (root / "environment/compose.yaml").write_text("services: {}")
        (root / "tests").mkdir()
        (root / "tests/Dockerfile").write_text("FROM test")
        (root / "task.toml").write_text(f'''
[agent]
user = "runner"
[environment]
cpus = 4
memory_mb = {16384 if name == "fits" else 32768}
[verifier]
user = "grader"
environment_mode = "separate"
[verifier.environment]
memory_mb = 32768
''')

    def route(*checks):
        return routing.backend_plan("alice", names, True, review=True, checks=checks)

    for checks in [("rubrics",), ("format", "ngrams", "rubrics")]:
        plan = route(*checks)
        assert plan["backend"] == "mixed"
        assert plan["task_backends"]["fits"] == {"backend": "k8s"}
        assert plan["task_backends"]["large"] == {
            "backend": "docker", "fallback_reason": "agent memory_mb=32768 exceeds K8s limit 16384"}
    assert route("format", "ngrams")["backend"] == "k8s"
    assert route("rubrics", "oracle-nop")["backend"] == "docker"


def test_offline_gradle_verifier_routes_to_loopback_capable_docker(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(cluster, "settings", lambda: {"docker_fallback": True})
    monkeypatch.setattr(routing.store, "find_task_payload", lambda *args: tmp_path)
    (tmp_path / "environment").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/Dockerfile").write_text("FROM test")
    (tmp_path / "tests/verify.sh").write_text("gradle --offline --no-daemon classes")
    (tmp_path / "task.toml").write_text(
        '[verifier.environment]\nnetwork_mode="no-network"\n'
    )
    plan = routing.backend_plan("alice", ["task"], True)["task_backends"]["task"]
    assert plan["backend"] == "docker"
    assert "loopback" in plan["fallback_reason"]


def test_chroot_verifier_routes_to_docker(tmp_path, monkeypatch):
    monkeypatch.setattr(cluster, "settings", lambda: {"docker_fallback": True})
    monkeypatch.setattr(routing.store, "find_task_payload", lambda *args: tmp_path)
    monkeypatch.setattr(
        "cosmosforge.core.k8s.rollout_network.network_fallback_reason",
        lambda task, **kwargs: None,
    )
    (tmp_path / "environment").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/Dockerfile").write_text("FROM test")
    (tmp_path / "tests/sandbox.py").write_text('subprocess.run(["/usr/sbin/chroot", root, cmd])')
    (tmp_path / "task.toml").write_text('[verifier.environment]\nnetwork_mode = "no-network"\n')
    plan = routing.backend_plan("alice", ["task"], True)["task_backends"]["task"]
    assert plan == {"backend": "docker", "fallback_reason": "verifier requires Docker chroot support"}


def test_non_root_and_separate_verifier_use_docker(tmp_path, monkeypatch):
    monkeypatch.setattr(cluster, "settings", lambda: {"docker_fallback": True})
    monkeypatch.setattr(
        "cosmosforge.core.k8s.rollout_network.network_fallback_reason",
        lambda task, **kwargs: None,
    )
    monkeypatch.setattr(
        routing.store, "find_task_payload", lambda owner, task: tmp_path / task
    )
    for name, settings in {
        "nonroot": '[agent]\nuser = "solver"\n',
        "numeric": '[agent]\nuser = 1000\n',
        "nonroot-verifier": '[agent]\nuser = "solver"\n[verifier]\nuser = "grader"\n',
        "nonroot-compose": '[agent]\nuser = "solver"\n',
        "separate": "[verifier.environment]\n",
        "simple": "",
    }.items():
        directory = tmp_path / name
        (directory / "environment").mkdir(parents=True)
        (directory / "task.toml").write_text(settings)
    (tmp_path / "nonroot-compose/environment/compose.yaml").write_text("services: {}")
    names = ["nonroot", "numeric", "nonroot-verifier", "nonroot-compose", "separate", "simple"]
    plan = routing.backend_plan("alice", names, True)[
        "task_backends"
    ]
    assert plan["nonroot"]["backend"] == "docker"
    assert plan["separate"]["backend"] == "k8s"
    assert plan["simple"]["backend"] == "k8s"
    plan = routing.backend_plan("alice", names, True, review=True, checks=["oracle-nop"])["task_backends"]
    assert plan["nonroot"] == {"backend": "k8s"}
    assert plan["numeric"]["backend"] == "docker"
    assert plan["nonroot-verifier"]["fallback_reason"] == "verifier user=grader requires Docker user switching"
    assert plan["nonroot-compose"]["fallback_reason"] == "agent requires Docker Compose"


def test_restricted_task_network_routes_to_docker(tmp_path, monkeypatch):
    monkeypatch.setattr(cluster, "settings", lambda: {"docker_fallback": True})
    monkeypatch.setattr(
        routing.store, "find_task_payload", lambda owner, task: tmp_path / task
    )
    for name, policy in {
        "public": "public",
        "offline": "no-network",
        "allowlisted": "allowlist",
    }.items():
        directory = tmp_path / name
        (directory / "environment").mkdir(parents=True)
        suffix = 'allowed_hosts = ["example.com"]\n' if policy == "allowlist" else ""
        (directory / "task.toml").write_text(
            f'[environment]\nnetwork_mode = "{policy}"\n{suffix}'
        )
    plans = routing.backend_plan("alice", ["public", "offline", "allowlisted"], True)[
        "task_backends"
    ]
    assert plans["public"]["backend"] == "docker"
    assert "public task network access" in plans["public"]["fallback_reason"]
    assert plans["offline"]["backend"] == "docker"
    assert plans["allowlisted"]["backend"] == "docker"


def test_override_is_rollout_only_and_recorded(tmp_path, monkeypatch):
    monkeypatch.setattr(cluster, 'settings', lambda: {'docker_fallback': True,
        'public_proxy': 'http://proxy', 'rollout_override_no_network': True})
    monkeypatch.setattr(cluster, 'review_settings', cluster.settings)
    monkeypatch.setattr(routing.store, 'find_task_payload', lambda *args: tmp_path)
    (tmp_path / 'environment').mkdir()
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests/Dockerfile').write_text('FROM test')
    (tmp_path / 'task.toml').write_text('[environment]\nnetwork_mode="no-network"\n'
        '[verifier]\nenvironment_mode="separate"\n'
        '[verifier.environment]\nnetwork_mode="no-network"\n')
    plan = routing.backend_plan('alice', ['task'], True)['task_backends']['task']
    assert plan['backend'] == 'k8s'
    assert plan['network_override']['agent'] == 'public'
    review = routing.backend_plan('alice', ['task'], True, review=True)['task_backends']['task']
    assert 'network_override' not in review


def test_landlock_abi3_stays_on_k8s(tmp_path, monkeypatch):
    from cosmosforge.core.k8s.isolation.compatibility import landlock_abi
    monkeypatch.setattr(cluster, "review_settings", lambda: {"docker_fallback": True, "public_proxy": True})
    monkeypatch.setattr(routing.store, "find_task_payload", lambda owner, task: tmp_path)
    (tmp_path / "environment").mkdir()
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "Dockerfile").write_text("FROM scratch")
    (tmp_path / "task.toml").write_text(
        '[environment]\nnetwork_mode="public"\n[verifier]\nenvironment_mode="separate"\n'
        '[verifier.environment]\nnetwork_mode="no-network"\n')
    helper = tests / "isolation.py"
    helper.write_text("# Landlock\nlibc.syscall(444, attr, 8, 0)")
    assert landlock_abi(tests) == 1
    helper.write_text("# Landlock\nTRUNCATE = 1 << 14\nlibc.syscall(444, attr, 8, 0)")
    assert landlock_abi(tests) == 3
    plan = routing.backend_plan("user", ["task"], True, review=True, checks=["oracle-nop"])
    assert plan["task_backends"]["task"] == {"backend": "k8s"}
    assert routing.backend_plan("user", ["task"], True, review=True, checks=["format"])["backend"] == "k8s"


def test_name_resolved_landlock_stays_on_k8s_for_review_and_rollout(tmp_path, monkeypatch):
    from cosmosforge.core.k8s.isolation.compatibility import landlock_abi
    settings = {"docker_fallback": True, "public_proxy": True}
    monkeypatch.setattr(cluster, "review_settings", lambda: settings)
    monkeypatch.setattr(cluster, "settings", lambda: settings)
    monkeypatch.setattr(routing.store, "find_task_payload", lambda owner, task: tmp_path)
    (tmp_path / "environment").mkdir()
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "Dockerfile").write_text("FROM scratch")
    (tmp_path / "task.toml").write_text(
        '[environment]\nnetwork_mode="public"\n[verifier]\nenvironment_mode="separate"\n'
        '[verifier.environment]\nnetwork_mode="no-network"\n')
    helper = tests / "worker.py"
    lookup = ('create, add, restrict = [seccomp.seccomp_syscall_resolve_name(b"landlock_" + suffix)\n'
              '    for suffix in (b"create_ruleset", b"add_rule", b"restrict_self")]\n')
    helper.write_text(lookup)
    assert landlock_abi(tests) == 0
    helper.write_text(lookup + 'abi = checked(libc.syscall(create, None, 0, 1))\n'
                      'rights = (1 << (13 + (abi >= 2) + (abi >= 3) + (abi >= 5))) - 1\n')
    assert landlock_abi(tests) == 1
    for review in (True, False):
        plan = routing.backend_plan("user", ["task"], True, review=review,
                                    checks=["oracle-nop"] if review else [])
        assert plan["task_backends"]["task"] == {"backend": "k8s"}
    helper.write_text('create = seccomp.seccomp_syscall_resolve_name(b"landlock_create_ruleset")\n'
                      'TRUNCATE = 1 << 14\nlibc.syscall(create, attr, 8, 0)')
    assert landlock_abi(tests) == 3


def test_public_dockerfile_rollout_with_named_agent(tmp_path, monkeypatch):
    monkeypatch.setattr(cluster, "settings", lambda: {
        "docker_fallback": True, "public_proxy": "proxy",
        "images": {"alice": {"task": {"agent": "image"}}},
    })
    monkeypatch.setattr(routing.store, "find_task_payload", lambda *args: tmp_path)
    (tmp_path / "environment").mkdir()
    (tmp_path / "environment/Dockerfile").write_text("FROM test\nUSER runner\n")

    def plan(user):
        (tmp_path / "task.toml").write_text(
            f'[agent]\nuser = {user}\n[environment]\nnetwork_mode = "public"\n'
        )
        return routing.backend_plan(
            "alice", ["task"], True, rollout_harness="claude-code"
        )["task_backends"]["task"]

    assert plan('"runner"') == {"backend": "k8s"}
    assert plan("1000")["backend"] == "docker"
    (tmp_path / "environment/compose.yaml").write_text("services: {}")
    assert plan('"runner"')["fallback_reason"] == "agent requires Docker Compose"
