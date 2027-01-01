"""Harbor transport for registered Linux images in a restricted namespace."""

import asyncio
import json
import math
import random
import re
import shlex
import uuid
from pathlib import Path

from harbor.environments.base import BaseEnvironment, ExecResult
from harbor.environments.capabilities import EnvironmentCapabilities
from harbor.models.task.config import NetworkMode

from cosmosforge.core.k8s.cluster import kubectl, selector
from cosmosforge.core.k8s.capacity_wait import shortage
from cosmosforge.core.k8s.isolation import identity, model_egress
from cosmosforge.core.k8s.instruments.layout import configured, layout
from cosmosforge.core.k8s.instruments.services import InstrumentServices
from cosmosforge.core.k8s.scheduling.admission import AdmissionWait, apply_agent_requests, create_pod
from cosmosforge.core.k8s.scheduling.transfers import PodTransfers
from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError


class KubernetesEnvironment(InstrumentServices, PodTransfers, BaseEnvironment):
    def __init__(self, *, cluster, attempt, images, lifetime_sec=7200, model_bridge=None,
                 capacity_path=None, admission=None, verifier_storage_mb=None, wait_for_retry_capacity=False,
                 firewall_image=None, capacity_start_sec=None, verifier_memory_mb=None,
                 oracle_agent_user=None, rollout_agent_user=None, **kwargs):
        self.cluster = cluster
        self.attempt = selector(attempt).split("=", 1)[1]
        self.pod = f"cf-review-{uuid.uuid4().hex}"
        # Trial names can contain __verifier__, and a verifier step can itself be named env.
        session = kwargs["session_id"]
        agent_session = f"{kwargs['trial_paths'].trial_dir.name}__env"
        self.role = "verifier" if session != agent_session and "__verifier__" in session else "agent"
        self.image = images.get(self.role)
        self.instrument = None
        self.compose = None
        self._main_stopped = self._exported = False
        directory = kwargs["environment_dir"]
        if configured(directory):
            from cosmosforge.core.environment.harbor_task import load_task_config
            self.compose = layout(directory, load_task_config(directory.parent),
                                  verifier=self.role == "verifier", staged=True)
            if not self.compose:
                raise ValueError("Unsupported Kubernetes Compose layout")
            self.instrument = self.compose.side
            if self.instrument:
                self.instrument_image = images.get("instrument")
                if not self.instrument_image:
                    raise ValueError("Kubernetes instrument image is missing")
        self.model_bridge = model_bridge if self.role == "agent" else None
        self.offline_bridge = bool(self.model_bridge and self.model_bridge.get("offline_client_key"))
        self.offline_verifier = bool(self.role == "verifier" and model_bridge
                                     and model_bridge.get("offline_client_key"))
        self._relay = None
        self.agent_user = (oracle_agent_user or rollout_agent_user) if self.role == "agent" else None
        self._agent_identity = None
        if self.agent_user and (not identity.named_user(self.agent_user) or firewall_image
                                or bool(self.model_bridge) != bool(rollout_agent_user)
                                or (oracle_agent_user and rollout_agent_user)):
            raise ValueError("Unsupported Kubernetes agent user or network policy")
        self.firewall_image = firewall_image if self.model_bridge else None
        if self.offline_bridge and (not self.instrument or self.firewall_image):
            raise ValueError("The ACK offline model relay requires an isolated instrument")
        self._firewall_failed = False
        self.guarded_image = self.image in images.get("guarded", [])
        self.lifetime_sec = lifetime_sec
        self.created = False
        self._installed_guard = False
        self.capacity_path = Path(capacity_path) if capacity_path else None
        self.wait_for_retry_capacity = wait_for_retry_capacity and self.role == "agent"
        self.capacity_start_sec = capacity_start_sec
        self.admission = admission
        self.verifier_storage_mb = verifier_storage_mb
        self.verifier_memory_mb = verifier_memory_mb
        super().__init__(**kwargs)

    @staticmethod
    def type():
        return "cosmosforge-k8s"

    @property
    def capabilities(self):
        firewall = bool(self.firewall_image or self.offline_bridge)
        return EnvironmentCapabilities(disable_internet=self.guarded_image,
                                       docker_compose=self.instrument is not None,
                                       network_allowlist=firewall,
                                       network_allowlist_ipv4_addresses=firewall,
                                       dynamic_network_policy=firewall)

    def validate_network_policy_support(self, network_policy=None):
        policy = network_policy or self.network_policy
        if (self.firewall_image or self.offline_bridge) and not (
            policy.network_mode == NetworkMode.NO_NETWORK or (
                policy.network_mode == NetworkMode.ALLOWLIST
                and policy.allowed_hosts == [model_egress.BRIDGE_HOST]
            )
        ):
            raise ValueError("Offline K8s rollouts can only access the managed model bridge")
        super().validate_network_policy_support(policy)

    async def _apply_network_policy(self, network_policy):
        if self.offline_bridge:
            if network_policy.network_mode == NetworkMode.ALLOWLIST:
                from cosmosforge.core.k8s.offline.relay import CONTAINER, Relay

                self._relay = Relay([*kubectl(self.cluster), "exec", "-i", self.pod, "-c", CONTAINER, "--"],
                                    self.model_bridge, self.model_bridge["offline_client_key"])
                await self._relay.start()
            else:
                await self._stop_relay()
            return
        if not self.firewall_image:
            return await super()._apply_network_policy(network_policy)
        if self._firewall_failed:
            raise RuntimeError("K8s model firewall state is unknown; aborting the trial")
        self._firewall_failed = True
        await model_egress.set_bridge_access(
            self._call, self.pod, enabled=network_policy.network_mode == NetworkMode.ALLOWLIST)
        self._firewall_failed = False

    def _validate_definition(self):
        if not self.image:
            raise ValueError("No registered K8s image for this environment")
        if self._host_mounts or self.extra_docker_compose_paths:
            raise ValueError("K8s does not support host mounts or Compose tasks")

    def _guard(self, args):
        if getattr(self, "_firewall_failed", False):
            raise RuntimeError("K8s model firewall state is unknown; aborting the trial")
        path = "/opt/cosmosforge/no-network" if self._installed_guard else "/usr/local/bin/cf-no-network"
        if getattr(self, "offline_bridge", False):
            return [path, "--model-loopback", *args]
        if self._network_disabled:
            if (getattr(self, "instrument", None) and self.cluster.get("offline_service_pods") is True
                    and not self.model_bridge):
                # The namespace's none policy blocks Pod egress. Permit local
                # TCP for the instrument while continuing to block other families.
                return [path, "--model-loopback", *args]
            return [path, *args]
        if getattr(self, "firewall_image", None):
            return [path, "--model-loopback", *args]
        return args

    async def _call(self, args, *, data=None, timeout=30, check=True, stdout=None, stdin=None,
                    replay_transfer=False, replay_short_request=False, transfer=None):
        bounded_request = replay_short_request or args[0] in {"get", "delete", "logs"}
        replay = replay_transfer or bounded_request
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout if timeout is not None else None
        # A short DNS outage must not discard a long-running Harbor agent.
        # Bound reconnection separately, including commands with no timeout.
        retry_deadline = min(deadline, loop.time() + 120) if deadline is not None else loop.time() + 120
        if transfer:
            retry_deadline = deadline
        for attempt in range(16):
            remaining = max(0, deadline - loop.time()) if deadline is not None else None
            request_timeout = min(12, remaining) if bounded_request and remaining is not None else remaining
            if transfer and request_timeout is not None:
                request_timeout = min(request_timeout, 180)
            try:
                code, out, err = await self._kubectl(
                    args, data=data, timeout=request_timeout, stdout=stdout, stdin=stdin)
            except TimeoutError as exc:
                if not replay:
                    raise
                if not bounded_request and transfer is None:
                    raise KubernetesTransportError(f"Kubernetes {args[0]} transfer timed out") from exc
                code, out, err = 1, b"", b"kubectl API request timed out"
            # Failures before connecting are safe to retry even for a command or Pod create.
            connect_error = re.fullmatch(
                rb"^(?:Unable to connect to the server: |error: )(?:.*: )?dial tcp: lookup [^\r\n]+: "
                rb"(?:try again|temporary failure(?: in name resolution)?|i/o timeout)$"
                rb"|^Unable to connect to the server: net/http: TLS handshake timeout$",
                err.strip(), re.IGNORECASE,
            )
            transport = re.search(rb"connection reset by peer|error reading from error stream|"
                                  rb"TLS handshake timeout|unexpected EOF|connection refused|"
                                  rb"http2: client connection lost|context deadline exceeded|"
                                  rb"kubectl API request timed out", err, re.IGNORECASE)
            no_output = not out and (stdout is None or stdout.tell() == 0)
            if not code or not ((connect_error and no_output) or (replay and transport)) or attempt == 15:
                break
            pause = random.uniform(0.5, 1.0) * min(2 ** attempt, 10)
            if retry_deadline - loop.time() <= pause:
                break
            if stdin is not None:
                stdin.seek(0)
            if stdout is not None:
                stdout.seek(0)
                stdout.truncate()
            await asyncio.sleep(pause)
        if code and args[0] == "exec" and b"container not found" in err.lower():
            from cosmosforge.core.k8s.scheduling.diagnostics import container_exit

            paths = getattr(self, "trial_paths", None)
            detail = await container_exit(self._kubectl, self.pod, args,
                                          paths.trial_dir if paths else None)
            if detail:
                err = err.rstrip() + b"\n" + detail.encode()
        if check and code:
            error = KubernetesTransportError if connect_error or transport else RuntimeError
            detail = err.decode(errors="replace").strip() or f"kubectl exited {code}"
            if transfer:
                detail = f"Kubernetes {transfer}: {detail}"
            raise error(detail)
        return code, out, err

    async def _kubectl(self, args, *, data, timeout, stdout, stdin):
        process = await asyncio.create_subprocess_exec(
            *kubectl(self.cluster), *args,
            stdin=stdin if stdin is not None else asyncio.subprocess.PIPE if data is not None else None,
            stdout=stdout if stdout is not None else asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        communication = asyncio.create_task(process.communicate(data))
        try:
            out, err = await asyncio.wait_for(asyncio.shield(communication), timeout)
        except BaseException:
            if process.returncode is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            # Keep draining pipe buffers so the subprocess transport can close.
            if not communication.done():
                await communication
            raise
        return process.returncode, out, err

    def _set_cluster_resources(self, containers):
        if not self.cluster.get("cpu_memory_ratio"):
            return
        for container in containers:
            resources = container["resources"]
            request = resources["requests"]
            cpu = (float(request["cpu"][:-1]) / 1000 if request["cpu"].endswith("m")
                   else float(request["cpu"]))
            memory = int(request["memory"].removesuffix("Mi"))
            half_cores = math.ceil(max(1, cpu * 2, memory / 1024))
            request.update(cpu=f"{500 * half_cores}m", memory=f"{1024 * half_cores}Mi")
            resources["limits"] = {**request, "cpu": str(half_cores)}

    def _apply_review_request_canary(self, pod):
        cohort = self.cluster.get("review_request_canary")
        if not cohort or self.role != "agent":
            return
        resources = pod["spec"]["containers"][0]["resources"]
        requests = resources["requests"]
        # Cap each resource independently after Compose and cluster policy.
        cpu = requests["cpu"]
        cores = float(cpu[:-1]) / 1000 if cpu.endswith("m") else float(cpu)
        memory = int(requests["memory"].removesuffix("Mi"))
        standard_tier = cohort.get("standard_tier") and cores == 2 and memory == 4096
        if standard_tier:
            reduced = {"cpu": "1", "memory": "2048Mi"}
        else:
            reduced = {}
            if cores > 2:
                reduced["cpu"] = "2"
            if memory > 4096:
                reduced["memory"] = "4096Mi"
        if not reduced:
            return
        labels = pod["metadata"]["labels"]
        labels["cosmosforge-review-kind"] = cohort["kind"]
        labels["cosmosforge-review-request"] = "reduced" if cohort["selected"] else "control"
        if standard_tier:
            labels["cosmosforge-review-request-tier"] = "2cpu-4gi"
        if cohort["selected"]:
            resources["requests"] = {**requests, **reduced}

    def _task_capabilities(self):
        allowed = ["CHOWN", "DAC_OVERRIDE", "FOWNER"]
        # The firewall identifies the model bridge by UID. Keep its identity out of reach.
        if not self.firewall_image:
            allowed.extend(["SETUID", "SETGID"])
        if self.role == "verifier":
            # Separate graders create /dev/null inside a chroot and reap their child processes.
            allowed.extend(["KILL", "MKNOD", "SYS_CHROOT"])
        return {"drop": ["ALL"], "add": allowed}

    async def start(self, force_build=False):
        if (self.firewall_image or self.offline_bridge or self.offline_verifier) and not self._network_disabled:
            raise ValueError("The offline rollout firewall requires a no-network baseline")
        storage_mb = self._effective_storage_mb
        if storage_mb is None and self.role == "verifier":
            storage_mb = self.verifier_storage_mb
        memory_mb = self._effective_memory_mb
        if memory_mb is None and self.role == "verifier":
            memory_mb = self.verifier_memory_mb
        self.implicit_pod_storage = storage_mb is None
        self.pod_storage_mb = storage_mb or 1024
        resources = {"cpu": str(self._effective_cpus or 1),
                     "memory": f"{memory_mb or 1024}Mi",
                     "ephemeral-storage": f"{self.pod_storage_mb}Mi"}
        pod = {"apiVersion": "v1", "kind": "Pod",
               "metadata": {"name": self.pod, "annotations": {"kubectl.kubernetes.io/default-container": "task"},
                            "labels": {"cosmosforge-attempt": self.attempt, "cosmosforge-role": self.role}},
               "spec": {"restartPolicy": "Never", "automountServiceAccountToken": False,
                        "activeDeadlineSeconds": self.lifetime_sec, "terminationGracePeriodSeconds": 1,
                        "nodeSelector": {"kubernetes.io/os": "linux", "kubernetes.io/arch": "amd64"},
                        "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}},
                        "containers": [{"name": "task", "image": self.image,
                                        "command": self._guard(["/bin/sh", "-ec",
                                            "mkdir -p /logs/agent /logs/verifier /logs/artifacts; exec sleep infinity"]),
                                        "resources": {"requests": resources, "limits": resources},
                                        "securityContext": {"runAsUser": 0, "allowPrivilegeEscalation": False,
                                                            "capabilities": self._task_capabilities()}}]}}
        if self.offline_bridge:
            from cosmosforge.core.k8s.offline.relay import container

            pod["spec"]["containers"].append(container(self.model_bridge))
        elif self.model_bridge:
            from cosmosforge.core.k8s.model import container

            pod["spec"]["containers"].append(container(self.model_bridge, isolated=bool(self.firewall_image)))
        if self.firewall_image:
            pod["spec"]["initContainers"] = [model_egress.firewall_container(self.firewall_image)]
            pod["spec"]["containers"][0]["env"] = [
                {"name": key, "value": model_egress.BRIDGE_HOST} for key in ("NO_PROXY", "no_proxy")
            ]
        containers = pod["spec"]["containers"]
        if self._network_is_public and (proxy := self.cluster.get("public_proxy")):
            # ACK admits DNS and the public egress proxy only for this label.
            pod["metadata"]["labels"]["network-mode"] = "public"
            env = dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"), proxy)
            env.update(NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
            containers[0]["env"] = [{"name": key, "value": value} for key, value in env.items()]
        if self.compose:
            from cosmosforge.core.k8s.instruments.compose import apply_main
            apply_main(containers[0], self.compose.main)
        if self.instrument:
            from cosmosforge.core.k8s.instruments.pod import attach
            if self.task_env_config.network_mode == NetworkMode.NO_NETWORK:
                if (not self._network_disabled or
                        (not self.offline_bridge and (self.model_bridge
                         or self.cluster.get("offline_service_pods") is not True))):
                    raise ValueError("Offline instrument requires a dedicated no-egress Pod without a model bridge")
                pod["metadata"]["labels"]["network-mode"] = "none"
            elif not self._network_is_public:
                raise ValueError("Unsupported instrument network policy")
            attach(pod, self.instrument, self.instrument_image)
        if self.offline_verifier:
            pod["metadata"]["labels"]["network-mode"] = "none"
        self._set_cluster_resources(containers)
        self._apply_review_request_canary(pod)
        if self.role == "agent" and not (self.compose or self.instrument or self.cluster.get("cpu_memory_ratio")):
            apply_agent_requests(pod, self.cluster.get("agent_request_reduced"))
        # Mark ownership before create: a timed-out request may still create the Pod.
        marker = self.capacity_path / "capacity-wait" if self.capacity_path else None

        def on_wait(reason):
            self.created = False
            if marker:
                marker.write_text(reason)

        async def call(args, **kwargs):
            if args[0] == "create":
                self.created = True
            return await self._call(args, **kwargs)

        for _ in range(60):
            try:
                await create_pod(call, pod, self.role, self.admission, on_wait,
                                 wait_for_agent=self.wait_for_retry_capacity)
                if marker:
                    marker.unlink(missing_ok=True)
                break
            except AdmissionWait:
                on_wait("reserved")
                raise
            except RuntimeError as exc:
                if "(Forbidden)" in str(exc) or "(Invalid)" in str(exc):
                    self.created = False
                if self.created or "(Forbidden)" not in str(exc) or "exceeded quota:" not in str(exc):
                    if marker and self.wait_for_retry_capacity:
                        marker.unlink(missing_ok=True)
                    raise
                if marker:
                    marker.write_text("quota")
                    if self.role == "agent" and not self.wait_for_retry_capacity:
                        raise
                # Reviews have no queue marker. Wait inside Harbor's startup
                # deadline instead of exhausting check retries on a full quota.
                await asyncio.sleep(random.uniform(8, 12))
        else:
            raise RuntimeError(f"{self.role.capitalize()} Pod is waiting for Kubernetes quota")
        blocked = 0
        polls = 300 if marker and self.role == "verifier" else 180
        if self.capacity_start_sec and (self.role == "verifier" or self.wait_for_retry_capacity):
            polls = max(polls, math.ceil(self.capacity_start_sec / 2))
        status = {}
        outage_since = None
        for _ in range(polls):
            try:
                _, out, _ = await self._call(["get", "pod", self.pod, "-o", "json"], timeout=60)
            except (KubernetesTransportError, TimeoutError):
                now = asyncio.get_running_loop().time()
                if outage_since is None:
                    outage_since = now
                if now - outage_since >= 600:
                    raise
                await asyncio.sleep(3)
                continue
            outage_since = None
            status = json.loads(out)["status"]
            expected = {container["name"] for container in pod["spec"]["containers"]}
            ready = {container["name"] for container in status.get("containerStatuses", [])
                     if container.get("ready")}
            if expected <= ready:
                if self._network_disabled:
                    from cosmosforge.core.k8s.isolation import install_guard
                    await install_guard(self._call, self.pod)
                    self._installed_guard = True
                if self.role == "agent":
                    from cosmosforge.core.environment.cpu_budget import install_cpu_budget
                    await install_cpu_budget(self)
                    await self._upload_environment_dir_after_start()
                    if self.agent_user:
                        self._agent_identity = await identity.prepare(self, self.agent_user)
                if self.model_bridge and not self.offline_bridge:
                    from cosmosforge.core.k8s.model import start_bridge
                    await start_bridge(self._call, self.pod, self.model_bridge)
                if marker:
                    if self.role == "agent":
                        (marker.parent / "agent-started").touch()
                    marker.unlink(missing_ok=True)
                return
            reason = shortage(status) if marker else None
            blocked = blocked + 1 if reason else 0
            if reason:
                marker.write_text(reason)
                if self.role == "agent" and not self.wait_for_retry_capacity and blocked >= 5:
                    break
            elif marker:
                marker.unlink(missing_ok=True)
            terminated = [item for item in status.get("containerStatuses", [])
                          if "terminated" in item.get("state", {})]
            if terminated:
                details = []
                for item in terminated:
                    _, out, err = await self._call(
                        ["logs", self.pod, "-c", item["name"], "--tail=30"], check=False)
                    details.append(f"{item['name']}: {item['state']['terminated']}; "
                                   + (out or err or b"").decode(errors="replace")[-2000:])
                raise RuntimeError("Pod container exited before readiness: " + "; ".join(details))
            if status.get("phase") in {"Failed", "Succeeded"}:
                break
            await asyncio.sleep(2)
        raise RuntimeError(f"Pod did not become ready: {status}")

    async def _stop_relay(self):
        relay, self._relay = getattr(self, "_relay", None), None
        if relay:
            await relay.stop()

    async def stop(self, delete=True):
        await self._stop_relay()
        if self.created and delete:
            # The queue worker verifies attempt resources are gone before
            # publishing the result. Harbor only needs deletion acknowledged.
            await self._call(["delete", "pod", self.pod, "--ignore-not-found", "--wait=false"], timeout=60)
            self.created = False

    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None):
        user = self._resolve_user(user)
        user_command = []
        if user not in identity.ROOT_USERS:
            account = getattr(self, "_agent_identity", None)
            if not account or user != account.name:
                raise ValueError("K8s cannot run as this user; submit this task with Docker fallback")
            user_command = account.command()
        exports = ["export " + shlex.quote(f"{k}={v}") for k, v in (self._merge_env(env) or {}).items()]
        if cwd:
            exports.append("cd " + shlex.quote(cwd) + " || exit")
        script = "\n".join(["set -o pipefail", *exports, command, ""]).encode()
        from cosmosforge.core.k8s.scheduling import agent_exec

        is_agent = getattr(self, "role", None) == "agent" and agent_exec.is_agent_command(command)
        try:
            if is_agent:
                detached = await asyncio.wait_for(agent_exec.run(self, script, user_command=user_command),
                                                  timeout=timeout_sec)
                if detached is not None:
                    code, out, err = detached
                    return ExecResult(return_code=code, stdout=out.decode(errors="replace"),
                                      stderr=err.decode(errors="replace"))
            code, out, err = await self._call(["exec", "-i", self.pod, "--",
                                              *self._guard([*user_command, "/bin/bash", "-s"])],
                                              data=script, timeout=timeout_sec, check=False)
        finally:
            if is_agent and getattr(self, "model_bridge", None):
                from cosmosforge.core.k8s.model import collect_usage

                await collect_usage(self)
        if getattr(self, "role", None) == "verifier" or (
                command.startswith("(/tests/") and "test-stdout.txt" in command):
            from cosmosforge.core.environment.diagnostics.verifier import record
            record(self.trial_paths, command, code, err.decode(errors="replace"))
        return ExecResult(return_code=code, stdout=out.decode(errors="replace"), stderr=err.decode(errors="replace"))
