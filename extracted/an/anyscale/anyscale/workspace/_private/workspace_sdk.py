import concurrent.futures
from functools import partial
import importlib.resources
import os
import shlex
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from typing import cast, ClassVar, Dict, List, NamedTuple, Optional, Tuple, Union
from urllib.parse import urlparse

import click

from anyscale._private.models.model_base import ResultIterator
from anyscale._private.workload.workload_sdk import WorkloadSDK
from anyscale.client.openapi_client.models import (
    CreateExperimentalWorkspace,
    ExperimentalWorkspace,
)
from anyscale.client.openapi_client.models.resource_tag_resource_type import (
    ResourceTagResourceType,
)
from anyscale.client.openapi_client.models.session_state import SessionState
from anyscale.client.openapi_client.models.workspace_ssh_details import (
    WorkspaceSshDetails,
)

# From `rest`, not `exceptions`: that file is imported under two module names, and the
# qualified path yields a class the client never raises.
from anyscale.client.openapi_client.rest import ApiException
from anyscale.utils.name_utils import validate_resource_name
from anyscale.utils.runtime_env import parse_requirements_file
from anyscale.workspace.models import (
    UpdateWorkspaceConfig,
    Workspace,
    WorkspaceConfig,
    WorkspaceSortField,
    WorkspaceSortOrder,
    WorkspaceState,
)


SSH_TEMPLATE = """
Host Head-Node
  HostName {head_node_ip}
  User ubuntu
  IdentityFile {key_path}
  StrictHostKeyChecking false
  UserKnownHostsFile /dev/null
  IdentitiesOnly yes
  LogLevel ERROR

Host {name}
  HostName 0.0.0.0
  ProxyJump Head-Node
  Port 5020
  User ray
  IdentityFile {key_path}
  StrictHostKeyChecking false
  UserKnownHostsFile /dev/null
  IdentitiesOnly yes
  LogLevel ERROR
"""

# No jump host: a KubeRay workspace has no node to hop through. The tunnel is written into
# the config rather than passed only as `ssh -o`, because the config is documented as
# usable on its own (`ssh -F`, and Remote-SSH reads nothing else) -- without it ssh dials
# port 22 on the edge hostname, which answers nothing. Host key checking stays off to match
# the VM template, though here the key does persist across a restart.
SSH_TEMPLATE_KUBERAY = """
Host {name}
  HostName {name}
  Port {port}
  User ray
  IdentityFile {key_path}
  ProxyCommand {proxy_command}
  PreferredAuthentications publickey
  StrictHostKeyChecking false
  UserKnownHostsFile /dev/null
  IdentitiesOnly yes
  LogLevel ERROR
"""

# TODO(bryce): These options are already stated in the SSH_TEMPLATE, but we
# still pass them in the ssh command. It should be safe to remove them.
ANYSCALE_WORKSPACES_SSH_OPTIONS = [
    "-o",
    "StrictHostKeyChecking=no",
    "-o",
    "UserKnownHostsFile=/dev/null",
    "-o",
    "IdentitiesOnly=yes",
]


class _SshTarget(NamedTuple):
    """One workspace's SSH coordinates, however they were resolved."""

    hostname: Optional[str]
    key_name: str
    private_key: str
    token: Optional[str]
    # VM only: the jump host. A KubeRay workspace has none.
    head_node_ip: Optional[str]


# Far below the cluster access token's own TTL. The cache only has to survive one
# invocation; the SDK singleton it hangs off outlives that, because `anyscale.workspace.*`
# is held for the life of the calling process.
KUBERAY_SSH_DETAILS_TTL_S = 300.0

# HTTPS SSH constants for rsync
HTTPS_PORT = "443"
WSS_PATH = "/sshws"
PREFERRED_AUTH_METHOD = "PreferredAuthentications=publickey"


def _write_private_file(path: str, content: str) -> None:
    """Write `content` to `path`, readable only by this user.

    chmod as well as the opener: the opener's mode applies only when it creates the file,
    so one left 0644 by an older CLI in a reused directory keeps it. os.chmod, not fchmod,
    which Windows lacks before 3.13 (auth_controller.py does the same for credentials).
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", opener=partial(os.open, mode=0o600)) as f:
        os.chmod(path, 0o600)
        f.write(content)


class PrivateWorkspaceSDK(WorkloadSDK):
    _POLLING_INTERVAL_SECONDS = 10.0
    _WAIT_TIMEOUT_SECONDS = 1800.0
    # None, not {}: a mutable class attribute would be shared by every instance. Assigning
    # on first use makes it per-instance, which is per CLI invocation. The float is when
    # the entry was fetched, for the TTL below.
    _kuberay_ssh_details_cache: Optional[Dict[str, Tuple[float, WorkspaceSshDetails]]] = None

    _BACKEND_SESSION_STATE_TO_WORKSPACE_STATE: ClassVar[Dict[SessionState, WorkspaceState]] = {
        SessionState.STOPPED: WorkspaceState.TERMINATED,
        SessionState.TERMINATED: WorkspaceState.TERMINATED,
        SessionState.STARTINGUP: WorkspaceState.STARTING,
        SessionState.STARTUPERRORED: WorkspaceState.ERRORED,
        SessionState.RUNNING: WorkspaceState.RUNNING,
        SessionState.UPDATING: WorkspaceState.UPDATING,
        SessionState.UPDATINGERRORED: WorkspaceState.ERRORED,
        SessionState.STOPPING: WorkspaceState.TERMINATING,
        SessionState.TERMINATING: WorkspaceState.TERMINATING,
        SessionState.AWAITINGSTARTUP: WorkspaceState.STARTING,
        SessionState.AWAITINGFILEMOUNTS: WorkspaceState.STARTING,
        SessionState.TERMINATINGERRORED: WorkspaceState.ERRORED,
        SessionState.STOPPINGERRORED: WorkspaceState.ERRORED,
    }

    # From these the backend accepts a KubeRay start and never acts on it, since a start
    # only acts on a stopped workspace; unchecked, `wait` would time out on a reported start.
    # Keyed on SessionState: WorkspaceState folds the restartable Stopped into TERMINATED too.
    _KUBERAY_UNSTARTABLE_STATES: ClassVar[Dict[SessionState, str]] = {
        SessionState.TERMINATED: "its RayCluster no longer exists",
        SessionState.STARTUPERRORED: "it failed to start and has no RayCluster to start again",
    }

    def _resolve_to_workspace_model(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> ExperimentalWorkspace:
        if name is None and id is None:
            raise ValueError("One of 'name' or 'id' must be provided.")

        if name is not None and id is not None:
            raise ValueError("Only one of 'name' or 'id' can be provided.")

        if id is not None and (cloud is not None or project is not None):
            raise ValueError("'cloud' and 'project' should only be used with 'name'.")

        model: Optional[ExperimentalWorkspace] = self.client.get_workspace(
            name=name, id=id, cloud=cloud, project=project
        )
        if model is None:
            if name is not None:
                raise ValueError(f"Workspace with name '{name}' was not found.")
            else:
                raise ValueError(f"Workspace with ID '{id}' was not found.")

        return model

    def create(self, config: WorkspaceConfig) -> str:
        if not config or config.name is None:
            raise ValueError("Workspace name must be configured")

        name = config.name
        # Reject disallowed characters at the write boundary: a name outside the
        # allowed set is written verbatim into the generated SSH `Host` alias, so
        # `ssh`/Remote-SSH into the workspace later fails with "hostname contains
        # invalid characters". The read path stays unvalidated, so a workspace
        # with a legacy invalid name remains readable and renamable for
        # remediation.
        validate_resource_name(name)

        compute_config_id, cloud_id = self.resolve_compute_config_and_cloud_id(
            compute_config=config.compute_config,
            cloud=config.cloud,  # type: ignore
        )

        project_id = self.client.get_project_id(parent_cloud_id=cloud_id, name=config.project)

        build_id = None

        if config.containerfile is not None:
            build_id = self._image_sdk.build_image_from_containerfile(
                name=f"image-for-workspace-{name}",
                containerfile=self.get_containerfile_contents(config.containerfile),
                containerfile_path=config.containerfile,
                ray_version=config.ray_version,
                cloud_id=cloud_id,
            )
        elif config.image_uri is not None:
            build_id = self._image_sdk.registery_image(
                image_uri=config.image_uri,
                registry_login_secret=config.registry_login_secret,
                ray_version=config.ray_version,
                cloud_id=cloud_id,
            )

        dynamic_requirements = None
        if config.requirements and self._image_sdk.enable_image_build_for_tracked_requirements:
            requirements = (
                parse_requirements_file(config.requirements)
                if isinstance(config.requirements, str)
                else config.requirements
            )
            if requirements:
                build_id = self._image_sdk.build_image_from_requirements(
                    name=f"image-for-workspace-{name}",
                    base_build_id=self.client.get_default_build_id(),
                    requirements=requirements,
                    cloud_id=cloud_id,
                )
        elif config.requirements:
            dynamic_requirements = (
                parse_requirements_file(config.requirements)
                if isinstance(config.requirements, str)
                else config.requirements
            )

        if build_id is None:
            build_id = self.client.get_default_build_id()

        workspace_id = self.client.create_workspace(
            model=CreateExperimentalWorkspace(
                name=name,
                project_id=project_id,
                compute_config_id=compute_config_id,
                cluster_environment_build_id=build_id,
                idle_timeout_minutes=config.idle_termination_minutes,
                cloud_id=cloud_id,
                tags=config.tags,
                priority=config.priority,
                skip_start=True,
            )
        )

        self._logger.info(f"Workspace created successfully id: {workspace_id}")

        if dynamic_requirements:
            self.client.update_workspace_dependencies_offline_only(
                workspace_id=workspace_id, requirements=dynamic_requirements
            )
            self._logger.info(f"Applied dynamic requirements to workspace id: {name}")
        if config.env_vars:
            self.client.update_workspace_env_vars_offline_only(
                workspace_id=workspace_id, env_vars=config.env_vars
            )
            self._logger.info(f"Applied environment variables to workspace id: {name}")

        return workspace_id

    def start(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> str:
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )
        if workspace_model.kuberay_cr_id:
            reason = self._KUBERAY_UNSTARTABLE_STATES.get(workspace_model.state)
            if reason is not None:
                raise ValueError(
                    f"Workspace '{workspace_model.name}' cannot be started: {reason}."
                )
        self.client.start_workspace(workspace_model.id)
        self.logger.info(f"Starting workspace '{workspace_model.name}'")
        return workspace_model.id

    def terminate(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> str:
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )
        self.client.terminate_workspace(workspace_model.id)
        self.logger.info(f"Terminating workspace '{workspace_model.name}'")
        return workspace_model.id

    def delete(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> str:
        # Unlike start or terminate, no default cloud or project: a name looked up in the
        # wrong project would delete that project's same-named workspace.
        if name is not None and id is None and (cloud is None or project is None):
            raise ValueError("'cloud' and 'project' are required when using 'name'.")
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )
        # Deliberately no client-side state check, unlike start(): no wait follows a delete, so
        # the server's 409 is the gate, and a copy of its _KUBERAY_DELETABLE_STATES would drift.
        # The workspace id, never cluster_id: for a KubeRay workspace that is its kcr_ id.
        self.client.delete_workspace(workspace_model.id)
        self.logger.info(
            f"Workspace '{workspace_model.name}' (ID: {workspace_model.id}) has been deleted."
        )
        return workspace_model.id

    def status(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> str:
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )

        status = self._get_workspace_status(workspace_model)
        return status

    def wait(  # noqa: PLR0912
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        timeout_s: float = _WAIT_TIMEOUT_SECONDS,
        state: Union[str, WorkspaceState] = WorkspaceState.RUNNING,
        interval_s: float = _POLLING_INTERVAL_SECONDS,
    ):
        if not isinstance(timeout_s, (int, float)):
            raise TypeError("timeout_s must be a float")
        if timeout_s <= 0:
            raise ValueError("timeout_s must be >= 0")

        if not isinstance(interval_s, (int, float)):
            raise TypeError("interval_s must be a float")
        if interval_s <= 0:
            raise ValueError("interval_s must be >= 0")

        if isinstance(state, str):
            try:
                state = WorkspaceState.validate(state)
            except KeyError:
                raise ValueError(f"Invalid state: {state}")

        if not isinstance(state, WorkspaceState):
            raise TypeError("'state' must be a WorkspaceState.")

        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )

        workspace_id_or_name = workspace_model.id or workspace_model.name
        curr_state = self._get_workspace_status(workspace_model)

        self.logger.info(
            f"Waiting for workspace '{workspace_id_or_name}' to reach target state {state}, currently in state: {curr_state}"
        )
        for _ in self.timer.poll(timeout_s=timeout_s, interval_s=interval_s):
            # Re-resolved, not reused: for a KubeRay workspace the state lives on this row,
            # so polling a model fetched once would never observe the transition.
            new_state = self._get_workspace_status(
                self._resolve_to_workspace_model(id=workspace_model.id)
            )

            if new_state != curr_state:
                self.logger.info(
                    f"Workspace '{workspace_id_or_name}' transitioned from {curr_state} to {new_state}"
                )
                curr_state = new_state

            if curr_state == state:
                self.logger.info(
                    f"Workspace '{workspace_id_or_name}' reached target state, exiting"
                )
                break
        else:
            raise TimeoutError(
                f"Workspace '{workspace_id_or_name}' did not reach target state {state} within {timeout_s}s. Last seen state: {curr_state}."
            )

    def _get_workspace_status(self, workspace_model: ExperimentalWorkspace) -> WorkspaceState:
        if workspace_model.kuberay_cr_id:
            # No `sessions` row to read a cluster state off. The workspace row carries its
            # own, settled from the observed CR state, in the same vocabulary.
            return self._convert_cluster_state_to_workspace_state(workspace_model.state)

        cluster = self.client.get_workspace_cluster(workspace_model.id)
        if not cluster:
            raise ValueError(f"Workspace {workspace_model.id} cluster not found.")
        return self._convert_cluster_state_to_workspace_state(cluster.state)

    def _kuberay_ssh_details(self, workspace_id: str) -> WorkspaceSshDetails:
        """Memoized briefly: the config generator and the working-directory lookup both
        need it, and each call mints a cluster access token.

        Briefly, not for the life of the instance. The CLI exits in seconds, but an SDK
        caller holds the singleton as long as its process, and a token handed out hours
        later is one the edge has already stopped accepting.
        """
        if self._kuberay_ssh_details_cache is None:
            self._kuberay_ssh_details_cache = {}
        now = time.monotonic()
        cached = self._kuberay_ssh_details_cache.get(workspace_id)
        if cached is not None and now - cached[0] < KUBERAY_SSH_DETAILS_TTL_S:
            return cached[1]
        details = self.client.get_kuberay_workspace_ssh_details(workspace_id)
        self._kuberay_ssh_details_cache[workspace_id] = (now, details)
        return details

    def _resolve_ssh_target(
        self, workspace_model: ExperimentalWorkspace, *, with_tunnel: bool = True
    ) -> _SshTarget:
        """Where to connect, with what key and what token, for either compute stack.

        The KubeRay arm is one call: a `kcr_` workspace has no `sessions` row, so the
        head-node IP, key, hostname and token the VM arm looks up separately have no
        endpoint that resolves them.

        with_tunnel=False drops the VM arm's hostname and token, which cost two further
        endpoints: `--direct-ssh` and the legacy fallback exist to reach the shell
        without the tunnel and must not be made to depend on it. The KubeRay arm ignores
        the flag, since one response already carries everything.
        """
        if workspace_model.kuberay_cr_id:
            details = self._kuberay_ssh_details(workspace_model.id)
            return _SshTarget(
                hostname=details.hostname,
                key_name=details.key_name,
                private_key=details.private_key,
                token=details.cluster_access_token,
                head_node_ip=None,
            )

        ssh_key = self.client.get_cluster_ssh_key(workspace_model.cluster_id)
        hostname: Optional[str] = None
        token: Optional[str] = None
        if with_tunnel:
            cluster = self.client.get_workspace_cluster(workspace_model.id)
            if not cluster or not cluster.id:
                raise ValueError(f"Workspace {workspace_model.id} cluster not found.")
            hostname = self._get_https_public_hostname(cluster)
            token = self._get_https_cluster_access_token(str(cluster.id))
        return _SshTarget(
            hostname=hostname,
            key_name=ssh_key.key_name,
            private_key=ssh_key.private_key,
            token=token,
            head_node_ip=self.client.get_cluster_head_node_ip(workspace_model.cluster_id),
        )

    def generate_ssh_config_file(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        ssh_config_path: Optional[str] = None,
    ) -> Tuple[str, str]:
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )

        assert self._get_workspace_status(workspace_model) == WorkspaceState.RUNNING, (
            "Workspace must be running to generate SSH config file"
        )

        # Only the KubeRay template carries the tunnel. Asking for it on the VM path puts
        # the token endpoint between `--direct-ssh` and the shell it exists to reach
        # without one.
        target = self._resolve_ssh_target(
            workspace_model, with_tunnel=bool(workspace_model.kuberay_cr_id)
        )

        def _store_ssh_key(name: str, ssh_key: str, key_dir: str) -> str:
            key_path = os.path.join(key_dir, f"{name}.pem")
            _write_private_file(key_path, ssh_key)
            return key_path

        if ssh_config_path is None:
            ssh_config_path = tempfile.mkdtemp()

        key_path = _store_ssh_key(target.key_name, target.private_key, ssh_config_path)

        if workspace_model.kuberay_cr_id:
            if not target.hostname or not target.token:
                raise ValueError(
                    f"Workspace {workspace_model.id} has no SSH tunnel; it may not be running."
                )
            # From the target already resolved, not _build_https_proxy_command, which
            # would mint a second token and so a second expiry. The token file it writes
            # is what dates the directory; nothing refreshes it in place.
            proxy_command = self._create_https_proxy_command(
                target.hostname, target.token, ssh_config_path, target.key_name
            )
            if proxy_command is None:
                raise ValueError(
                    "Could not locate the Anyscale SSH tunnel helper. Reinstall the anyscale package."
                )
            # Host is the tunnel's own hostname: with no jump host there is nothing else
            # for ssh to resolve, and the ProxyCommand is what actually dials.
            ssh_config = SSH_TEMPLATE_KUBERAY.format(
                key_path=key_path,
                name=target.hostname,
                port=HTTPS_PORT,
                proxy_command=proxy_command,
            )
            host_name = target.hostname
        else:
            ssh_config = SSH_TEMPLATE.format(
                head_node_ip=target.head_node_ip,
                key_path=key_path,
                name=workspace_model.name,
            )
            host_name = workspace_model.name

        config_file_name = os.path.join(ssh_config_path, "config")
        _write_private_file(config_file_name, ssh_config)

        return host_name, config_file_name

    def run_command(
        self,
        command: str,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        direct_ssh: bool = False,
        **kwargs,
    ) -> subprocess.CompletedProcess:
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )
        command = self._in_default_dir(workspace_model.id, command)
        host_name, config_file = self.generate_ssh_config_file(id=workspace_model.id)

        # Prefer the HTTPS tunnel (legacy port-22 SSH is unreachable on k8s);
        # direct_ssh forces the legacy path, else fall back to it when HTTPS
        # can't be built. argv list (no shell) keeps the ProxyCommand intact.
        proxy_cmd = (
            None
            if direct_ssh
            else self._build_https_proxy_command(workspace_model.id, os.path.dirname(config_file))
        )
        if proxy_cmd is not None:
            ssh_cmd = (
                [
                    "ssh",
                    "-F",
                    config_file,
                    "-p",
                    HTTPS_PORT,
                    "-o",
                    f"ProxyCommand={proxy_cmd}",
                    "-o",
                    PREFERRED_AUTH_METHOD,
                ]
                + ANYSCALE_WORKSPACES_SSH_OPTIONS
                + [host_name, command]
            )
            return subprocess.run(
                ssh_cmd,
                check=kwargs.pop("check", False),
                **kwargs,
            )

        return subprocess.run(
            ["ssh"] + ANYSCALE_WORKSPACES_SSH_OPTIONS + ["-F", config_file, host_name, command],
            check=kwargs.pop("check", False),
            **kwargs,
        )

    def _in_default_dir(self, workspace_id: str, command: str) -> str:
        """Prefix ``command`` with a cd into the workspace's default directory.

        On the Kubernetes stack the sshd inside the Ray container starts the session in
        $HOME, not the working dir, so a command would run in /home/ray and a file it
        writes would never reach `workspace_v2 pull`. The VM stack's shell wrapper and
        KubeRay's ssh_setup.sh already cd there, so on those the cd is a no-op.

        Follows `workspace_v2 ssh`: a failed directory lookup raises (as it does for
        `ssh` and `pull`), and a failed cd prints a warning to stderr and runs the
        command where the session started, like `_create_directory_setup_command`.
        """
        default_dir_name = self.get_default_dir_name(id=workspace_id)
        if not default_dir_name:
            raise ValueError(f"Workspace '{workspace_id}' has no default directory.")
        return (
            f"cd ~/{shlex.quote(default_dir_name)} 2>/dev/null"
            ' || echo "Warning: could not cd into the workspace directory;'
            ' running in $PWD." >&2'
            f"; {command}"
        )

    def get_default_dir_name(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> str:
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )
        if workspace_model.kuberay_cr_id:
            # Admission fixes the mount at one path for every workspace, so the project's
            # directory name is the wrong answer here -- following it would cd into an
            # empty directory on any non-default project.
            details = self._kuberay_ssh_details(workspace_model.id)
            return os.path.basename(details.working_dir)
        return self.client.get_workspace_default_dir_name(workspace_model.id)

    def _parse_rsync_dry_run_output(self, dry_run_output: str) -> Tuple[List[str], List[str]]:
        """Parse rsync dry-run output to detect file changes vs additions.
        Note that --itemize-changes is needed to detect file changes.
        Format is like "<fcsT...... test.py" where:
        - First char indicates operations (>, <, *)
        - Third char (c or .) indicates if checksum changed (only if --checksum is used)

        Returns:
            Tuple of (modifying_files, deleting_files)
        """
        modifying_files = []
        deleting_files = []

        ITEMISZED_PREFIX_LEN = 12

        changes = dry_run_output.strip().split("\n")
        for line in changes:
            if not line:
                continue
            if line.startswith("*deleting"):
                # rsync pads "*deleting" with a version-dependent number of spaces
                # (1 on macOS rsync 2.6.9, 3 on rsync 3.x), so strip the keyword and
                # its trailing whitespace rather than slicing a fixed-width prefix.
                deleting_files.append(line[len("*deleting") :].lstrip())
            elif len(line) >= ITEMISZED_PREFIX_LEN and line[2] == "c":
                # Itemized line is "<fcsT...... name": 11 flag chars + 1 space.
                modifying_files.append(line[ITEMISZED_PREFIX_LEN:])

        return modifying_files, deleting_files

    def _dry_run_rsync(self, rsync_command: List[str], delete: bool):
        """Run rsync with --dry-run and warn if files are being deleted."""

        # --itemize-changes is needed to detect file changes
        dry_run_options = ["--dry-run", "--itemize-changes"]
        should_warn_delete = False

        if not delete:
            # --delete is needed to detect files that are being deleted in the destination
            should_warn_delete = True
            dry_run_options.append("--delete")

        try:
            result = subprocess.run(
                rsync_command + dry_run_options,
                capture_output=True,
                text=True,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            self._logger.error(f"Error running rsync command: {e}")
            self._logger.error(f">>> stdout: {e.stdout}")
            self._logger.error(f">>> stderr: {e.stderr}")
            raise RuntimeError(f"Rsync failed with return code {e.returncode}")

        _, deleting_files = self._parse_rsync_dry_run_output(result.stdout)

        if should_warn_delete and len(deleting_files):
            click.echo(
                "Detected files that exist in the destination but not in the source. The files will not be deleted by default. You can add '--delete' option to delete the files:"
            )
            click.echo("\n".join([click.style(file, fg="red") for file in deleting_files]))

    def _get_https_public_hostname(self, cluster) -> Optional[str]:
        """Extract public hostname from cluster for HTTPS connection."""
        # Attempt 1: Use cluster.hostname
        if hasattr(cluster, "hostname") and cluster.hostname:
            return cluster.hostname

        # Attempt 2: Fallback to parsing webterminal_auth_url
        if hasattr(cluster, "webterminal_auth_url") and cluster.webterminal_auth_url:
            parsed_url = urlparse(cluster.webterminal_auth_url)
            if parsed_url.netloc:
                return parsed_url.netloc

        return None

    def _get_https_cluster_access_token(self, cluster_id: str) -> Optional[str]:
        """Get cluster access token for HTTPS connection.

        None on failure, ApiException included. Every caller reads a missing token as "no
        tunnel" and falls back to standard SSH; letting the endpoint's own 4xx/5xx through
        instead turns a degraded path into a crash. ApiTypeError and ApiValueError are
        already covered, being a TypeError and a ValueError.
        """
        try:
            cluster_access_token = self.client._internal_api_client.get_cluster_access_token_api_v2_authentication_cluster_id_cluster_access_token_get(  # noqa: SLF001
                cluster_id=cluster_id
            )
            if not cluster_access_token:
                return None
            # Handle both str and bytes return types from API
            if isinstance(cluster_access_token, bytes):
                return cluster_access_token.decode("utf-8")
            return str(cluster_access_token)
        except (
            ApiException,
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
            RuntimeError,
        ) as e:
            self._logger.debug(f"Failed to get cluster access token: {type(e).__name__}")
            return None

    def _create_https_proxy_command(
        self,
        public_hostname: str,
        cluster_access_token: str,
        token_dir: str,
        name: str,
    ) -> Optional[str]:
        """Create the proxy command for HTTPS connection.

        The token goes to a 0600 file in `token_dir`; only its path is in the command.
        ssh runs a ProxyCommand through `sh -c`, so a token in that string would sit in
        a world-readable /proc/<pid>/cmdline for the life of the session.

        Named per workspace like the key, so generating into a directory already holding
        another workspace's config does not leave its copied-out Host block dialling that
        workspace with this one's token.
        """
        wss_url = f"wss://{public_hostname}{WSS_PATH}"

        try:
            with importlib.resources.path(
                "anyscale.utils", "ssh_websocket_proxy.py"
            ) as proxy_path:
                proxy_script_path = str(proxy_path)
        except (ModuleNotFoundError, ImportError) as e:
            self._logger.debug(f"Failed to create HTTPS proxy command: {type(e).__name__}")
            return None

        token_path = os.path.join(token_dir, f"{name}.token")
        _write_private_file(token_path, cluster_access_token)

        return " ".join(
            [
                shlex.quote(sys.executable),
                shlex.quote(proxy_script_path),
                shlex.quote(wss_url),
                "--token-file",
                shlex.quote(token_path),
            ]
        )

    def _build_https_proxy_command(self, workspace_id: str, token_dir: str) -> Optional[str]:
        """Build the WebSocket ProxyCommand for an HTTPS SSH tunnel.

        Returns None if an HTTPS connection cannot be set up (e.g. missing
        cluster info). The returned value is a shell command with its segments
        individually quoted, suitable as the value of ssh's `-o ProxyCommand=`.

        token_dir is where the token file lands -- the directory holding the generated
        config and key, so the three share a lifetime.
        """
        try:
            workspace_model = self._resolve_to_workspace_model(id=workspace_id)
            target = self._resolve_ssh_target(workspace_model)
            if not target.hostname or not target.token:
                return None

            return self._create_https_proxy_command(
                target.hostname, target.token, token_dir, target.key_name
            )
        except (AttributeError, KeyError, TypeError, ValueError, RuntimeError) as e:
            self._logger.debug(f"Failed to build HTTPS proxy command: {type(e).__name__}")
            return None

    def _build_https_ssh_command(self, workspace_id: str, config_file: str) -> Optional[str]:
        """Build the ssh command rsync runs as its `-e` remote shell, over the HTTPS tunnel.

        Returns None if HTTPS connection cannot be set up. rsync splits `-e` into ssh's
        argv itself, honouring quotes, so each word is quoted once here. proxy_cmd already
        quotes its own paths, so wrapping it in another pair of quotes would end at the
        first of those and split the ProxyCommand at any space in the install path.
        (run_command builds an argv list instead, avoiding a shell entirely.)
        """
        proxy_cmd = self._build_https_proxy_command(workspace_id, os.path.dirname(config_file))
        if not proxy_cmd:
            return None

        return shlex.join(
            [
                "ssh",
                "-F",
                config_file,
                "-p",
                HTTPS_PORT,
                "-o",
                f"ProxyCommand={proxy_cmd}",
                "-o",
                PREFERRED_AUTH_METHOD,
            ]
            + ANYSCALE_WORKSPACES_SSH_OPTIONS
        )

    def _execute_rsync_with_ssh_cmd(
        self,
        ssh_cmd: str,
        base_rsync_args: List[str],
        delete: bool,
    ) -> None:
        """Execute rsync with the given SSH command."""
        # Use -c (--checksum) to avoid retransmitting files that haven't changed
        args = ["rsync", "-rzlc", "-e", ssh_cmd] + base_rsync_args

        # Run dry-run first to detect deletions
        self._dry_run_rsync(args, delete)

        # Add --progress for real-time feedback (shows filenames and per-file transfer progress)
        args_with_progress = args + ["--progress"]
        try:
            subprocess.run(args_with_progress, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            self._logger.error(f">>> Error running rsync command: {e}")
            self._logger.error(f">>> stdout: {e.stdout}")
            self._logger.error(f">>> stderr: {e.stderr}")
            raise RuntimeError(f"Rsync failed with return code {e.returncode}")

    def _run_rsync(  # noqa: PLR0913
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        local_dir: Optional[str] = None,
        rsync_args: Optional[List[str]] = None,
        is_pull: bool = False,
        include_git_state: bool = False,
        delete: bool = False,
        direct_ssh: bool = False,
    ):
        workspace_model = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )

        default_dir_name = self.get_default_dir_name(id=workspace_model.id)

        local_dir = local_dir or os.getcwd()

        with tempfile.TemporaryDirectory() as tmp_dir:
            host_name, config_file = self.generate_ssh_config_file(
                id=workspace_model.id, ssh_config_path=tmp_dir
            )

            if is_pull:
                source = f"ray@{host_name}:~/{default_dir_name}/"
                destination = local_dir
            else:
                # Ensure source directory has trailing slash for consistent rsync behavior
                # This ensures we sync the contents of the directory, not the directory itself
                source = os.path.join(local_dir, "")  # Ensures trailing slash
                destination = f"ray@{host_name}:~/{default_dir_name}/"

            rsync_args = rsync_args or []

            # exclude .git/objects/info/alternates since we will repack the git repo if needed
            # exclude .anyscale.yaml for legacy reasons
            rsync_args += [
                "--exclude",
                ".git/objects/info/alternates",
                "--exclude",
                ".anyscale.yaml",
            ]

            # repack git repos if needed
            if include_git_state and is_pull:
                self.run_command(
                    id=workspace_model.id,
                    command=f"cd ~/{default_dir_name} && python -m snapshot_util repack_git_repos",
                    direct_ssh=direct_ssh,
                )
            elif not include_git_state:
                rsync_args += ["--exclude", ".git"]

            # Build base rsync args (without -e ssh command)
            base_rsync_args = [source, destination]
            if delete:
                # --delete removes files in the destination that are not in the source
                # Note: This preserves excluded files (like .git) and is compatible with all rsync implementations
                base_rsync_args.insert(0, "--delete")
            if rsync_args:
                base_rsync_args = rsync_args + base_rsync_args

            # rsync splits -e into ssh's argv itself, so each word is quoted once.
            direct_ssh_cmd = shlex.join(
                ["ssh", "-F", config_file] + ANYSCALE_WORKSPACES_SSH_OPTIONS
            )

            # Determine which SSH method to use (no fallback - use one or the other)
            if direct_ssh:
                # User explicitly requested direct SSH (port 22)
                ssh_cmd = direct_ssh_cmd
                click.echo("Syncing via direct SSH connection (port 22)...")
            else:
                # Use HTTPS if it can be configured, otherwise use direct SSH
                # Note: No automatic fallback on transfer failure - if HTTPS fails mid-transfer,
                # the operation fails and user can retry with --direct-ssh flag
                ssh_cmd = (
                    self._build_https_ssh_command(workspace_model.id, config_file)
                    or direct_ssh_cmd
                )

            # Execute rsync (no automatic fallback on failure)
            self._execute_rsync_with_ssh_cmd(ssh_cmd, base_rsync_args, delete)

    def pull(  # noqa: PLR0913
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        local_dir: Optional[str] = None,
        pull_git_state: bool = False,
        rsync_args: Optional[List[str]] = None,
        delete: bool = False,
        direct_ssh: bool = False,
    ):
        self._run_rsync(
            id=id,
            name=name,
            cloud=cloud,
            project=project,
            local_dir=local_dir,
            rsync_args=rsync_args,
            is_pull=True,
            include_git_state=pull_git_state,
            delete=delete,
            direct_ssh=direct_ssh,
        )

    def push(  # noqa: PLR0913
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        local_dir: Optional[str] = None,
        push_git_state: bool = False,
        rsync_args: Optional[List[str]] = None,
        delete: bool = False,
        direct_ssh: bool = False,
    ):
        self._run_rsync(
            id=id,
            name=name,
            cloud=cloud,
            project=project,
            local_dir=local_dir,
            is_pull=False,
            include_git_state=push_git_state,
            rsync_args=rsync_args,
            delete=delete,
            direct_ssh=direct_ssh,
        )

    def update(
        self,
        *,
        id: Optional[str],  # noqa: A002
        config: UpdateWorkspaceConfig,  # noqa: A002
    ) -> str:
        workspace = self.client.get_workspace(id=id)  # type: ignore

        if not workspace:
            raise ValueError(f"Workspace with id '{id}' was not found.")

        # Ahead of the rename and state checks: only tags can be applied to a KubeRay
        # workspace, in any state, so failing on either of those first only sends the user
        # round in circles.
        if workspace.kuberay_cr_id:
            self._update_kuberay_workspace(workspace, config)
            return id  # type: ignore

        # Reject a disallowed rename at the write boundary, but only when the
        # name actually changes. Re-supplying the current name (as a
        # `get -o yaml` round-trip does) or omitting it means "keep current", so
        # a workspace whose name predates the restriction stays updatable for
        # remediation. Checked before the TERMINATED-state gate so a genuine bad
        # rename still fails fast.
        if config.name is not None and config.name != workspace.name:
            validate_resource_name(config.name)

        current_status = self._get_workspace_status(workspace)
        if current_status != WorkspaceState.TERMINATED:
            raise ValueError(
                "Workspace must be in the TERMINATED state to be updated. Use `anyscale workspace terminate` to terminate the workspace, and `anyscale workspace wait` to wait for the workspace to terminate."
            )

        name = config.name or workspace.name

        compute_config_id = None
        if config.compute_config:
            compute_config_id, _ = self.resolve_compute_config_and_cloud_id(
                compute_config=config.compute_config,
                cloud=None,  # type: ignore
            )

        build_id = None
        if config.containerfile is not None:
            build_id = self._image_sdk.build_image_from_containerfile(
                name=f"image-for-workspace-{name}",
                containerfile=self.get_containerfile_contents(config.containerfile),
                containerfile_path=config.containerfile,
                ray_version=config.ray_version,
                cloud_id=workspace.cloud_id,
            )
        elif config.image_uri is not None:
            build_id = self._image_sdk.registery_image(
                image_uri=config.image_uri,
                registry_login_secret=config.registry_login_secret,
                ray_version=config.ray_version,
                cloud_id=workspace.cloud_id,
            )

        dynamic_requirements = None
        if config.requirements and self._image_sdk.enable_image_build_for_tracked_requirements:
            requirements = (
                parse_requirements_file(config.requirements)
                if isinstance(config.requirements, str)
                else config.requirements
            )
            if requirements:
                build_id = self._image_sdk.build_image_from_requirements(
                    name=f"image-for-workspace-{name}",
                    base_build_id=self.client.get_default_build_id(),
                    requirements=requirements,
                    cloud_id=workspace.cloud_id,
                )
        elif config.requirements:
            dynamic_requirements = (
                parse_requirements_file(config.requirements)
                if isinstance(config.requirements, str)
                else config.requirements
            )

        # First write: the backend may refuse a tag, which should leave the workspace as it was.
        self._apply_tags(workspace.id, config.tags)

        self.client.update_workspace(
            workspace_id=id,
            name=config.name,
            compute_config_id=compute_config_id,
            cluster_environment_build_id=build_id,
            idle_timeout_minutes=config.idle_termination_minutes,
            priority=config.priority,
        )

        self._logger.info(f"Workspace updated successfully id: {id}")

        if dynamic_requirements:
            self.client.update_workspace_dependencies_offline_only(
                workspace_id=id, requirements=dynamic_requirements
            )
            self._logger.info(f"Applied dynamic requirements to workspace id: {id}")
        if config.env_vars:
            self.client.update_workspace_env_vars_offline_only(
                workspace_id=id, env_vars=config.env_vars
            )
            self._logger.info(f"Applied environment variables to workspace id: {id}")

        return id  # type: ignore

    def _apply_tags(self, workspace_id: str, tags: Optional[Dict[str, str]]) -> None:
        """Upsert `tags` as `add_tags` does; an empty value asks for nothing."""
        if not tags:
            return
        self.client.upsert_resource_tags(ResourceTagResourceType.WORKSPACE, workspace_id, tags)
        self._logger.info(f"Applied tags to workspace id: {workspace_id}")

    def _update_kuberay_workspace(
        self, workspace: ExperimentalWorkspace, config: UpdateWorkspaceConfig
    ) -> None:
        self._refuse_kuberay_changes(workspace, config)
        if config.tags:
            self._apply_tags(workspace.id, config.tags)
        else:
            self._logger.info(
                f"Workspace '{workspace.id}' already has these settings; nothing to update."
            )

    def _refuse_kuberay_changes(
        self, workspace: ExperimentalWorkspace, config: UpdateWorkspaceConfig
    ) -> None:
        """Raise, naming them, if any fields in `config` would change a KubeRay workspace.

        Tags aren't among them: `_update_kuberay_workspace` applies those.
        """
        # What `get` reports for a KubeRay workspace: re-supplying the current value, as a
        # `get -o yaml` fed back does, is no change.
        current = {
            "name": workspace.name,
            "priority": workspace.priority,
            "image_uri": workspace.head_container_image,
            "idle_termination_minutes": workspace.idle_timeout_minutes,
        }
        changes = [
            field
            for field, value in current.items()
            if getattr(config, field) is not None and getattr(config, field) != value
        ]
        # `get` never reports these for one, so any value is a change; an empty value asks
        # for nothing, as on the VM path.
        changes += [
            field
            for field in (
                "compute_config",
                "containerfile",
                "registry_login_secret",
                "ray_version",
                "requirements",
                "env_vars",
            )
            if getattr(config, field)
        ]
        if changes:
            raise ValueError(
                f"Can't change {', '.join(changes)} on workspace '{workspace.id}': it runs on "
                "KubeRay, where only tags can be updated so far. Nothing was changed."
            )

    def _convert_cluster_state_to_workspace_state(self, state: SessionState) -> WorkspaceState:
        return cast(
            WorkspaceState,
            self._BACKEND_SESSION_STATE_TO_WORKSPACE_STATE.get(  # type: ignore
                state, WorkspaceState.UNKNOWN
            ),
        )

    def _convert_env_var_list_to_dict(self, env_vars: Optional[List[str]]) -> Dict[str, str]:
        if not env_vars:
            return {}
        return dict([env_var.split("=", 1) for env_var in env_vars])

    def _convert_requirements_str_to_list(self, requirements: Optional[str]) -> List[str]:
        if not requirements:
            return []
        return [req for req in requirements.split("\n") if req]

    def _to_workspace(
        self, workspace: ExperimentalWorkspace, *, include_config: bool = True
    ) -> Workspace:
        """Convert ExperimentalWorkspace to Workspace.

        Args:
            workspace: Internal workspace model from API
            include_config: If True, fetch full config (expensive). If False, only metadata.
        """
        state = self._BACKEND_SESSION_STATE_TO_WORKSPACE_STATE.get(
            workspace.state, WorkspaceState.UNKNOWN
        )

        # Optionally fetch expensive config data
        config = self._fetch_workspace_config(workspace) if include_config else None

        return Workspace(
            id=workspace.id or "",
            name=workspace.name or "",
            state=state,
            project_id=workspace.project_id,
            cloud_id=workspace.cloud_id,
            creator_id=workspace.creator_id,
            creator_email=workspace.creator_email,
            created_at=workspace.created_at,
            last_started_at=workspace.latest_started_at,
            cluster_id=workspace.cluster_id,
            config=config,
        )

    def _fetch_workspace_config(self, workspace: ExperimentalWorkspace) -> WorkspaceConfig:
        """Fetch full workspace configuration (expensive, makes multiple API calls).

        Optimizes performance by parallelizing independent API calls using ThreadPoolExecutor.
        ThreadPoolExecutor is appropriate here because the OpenAPI clients use synchronous I/O
        (requests library), not async/await.
        """
        if workspace.kuberay_cr_id:
            return self._fetch_kuberay_workspace_config(workspace)

        # First fetch cluster (needed for subsequent calls)
        cluster = self.client.get_workspace_cluster(workspace.id)
        if not cluster:
            raise ValueError(f"Workspace cluster with ID '{workspace.cluster_id}' was not found.")

        # Parallelize all independent API calls
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            # Submit all fetches in parallel - more Pythonic dict pattern
            futures = {
                "image_uri": executor.submit(
                    self._image_sdk.get_image_uri_from_build_id, cluster.build_id
                ),
                "image_build": executor.submit(self._image_sdk.get_image_build, cluster.build_id),
                "compute": executor.submit(
                    self.get_user_facing_compute_config, workspace.compute_config_id
                ),
                "cloud": executor.submit(self.client.get_cloud, cloud_id=workspace.cloud_id),
                "project": executor.submit(
                    self.client.get_project, project_id=workspace.project_id
                ),
                "artifacts": executor.submit(
                    self.client.get_workspace_proxied_dataplane_artifacts,
                    workspace_id=workspace.id,
                ),
            }

            # Collect all results - will raise exception if any call failed
            results = {key: future.result() for key, future in futures.items()}

        # Validate required results
        if not results["image_uri"]:
            raise ValueError(f"Failed to get image URI for build {cluster.build_id}.")
        if not results["image_build"]:
            raise ValueError(f"Failed to get image build {cluster.build_id}.")

        env_vars = self._convert_env_var_list_to_dict(results["artifacts"].environment_variables)
        requirements = self._convert_requirements_str_to_list(results["artifacts"].requirements)

        return WorkspaceConfig(
            name=workspace.name,
            compute_config=results["compute"],
            registry_login_secret=results["image_build"].registry_login_secret,
            image_uri=str(results["image_uri"]),
            requirements=requirements if requirements else None,
            idle_termination_minutes=cluster.idle_timeout,
            env_vars=env_vars,
            project=results["project"].name if results["project"] else None,
            cloud=results["cloud"].name if results["cloud"] else None,
            priority=workspace.priority,
        )

    def _fetch_kuberay_workspace_config(self, workspace: ExperimentalWorkspace) -> WorkspaceConfig:
        """A KubeRay workspace has no `sessions` row, compute config or Anyscale build to read,
        so its config is the row's own settings. The image is the head container's as the CR
        stood at import. Env vars and requirements are left out: only the VM node daemon
        applies the artifacts that hold them.
        """
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            cloud_future = executor.submit(self.client.get_cloud, cloud_id=workspace.cloud_id)
            project_future = executor.submit(
                self.client.get_project, project_id=workspace.project_id
            )
            cloud, project = cloud_future.result(), project_future.result()

        return WorkspaceConfig(
            name=workspace.name,
            image_uri=workspace.head_container_image or None,
            idle_termination_minutes=workspace.idle_timeout_minutes,
            project=project.name if project else None,
            cloud=cloud.name if cloud else None,
            priority=workspace.priority,
        )

    def get(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        include_config: bool = True,
    ) -> Workspace:
        """Get a workspace by name or ID.

        Args:
            include_config: If True, fetch full config (default). Set to False for efficiency.
        """
        workspace = self._resolve_to_workspace_model(
            id=id, name=name, cloud=cloud, project=project
        )
        return self._to_workspace(workspace, include_config=include_config)

    def list(  # noqa: PLR0913, PLR0917
        self,
        *,
        workspace_id: Optional[str] = None,
        name: Optional[str] = None,
        project: Optional[str] = None,
        cloud: Optional[str] = None,
        creator_id: Optional[str] = None,
        state_filter: Optional[Union[List[WorkspaceState], List[str]]] = None,
        tags_filter: Optional[Dict[str, List[str]]] = None,
        include_config: bool = False,
        sort_field: Optional[Union[str, WorkspaceSortField]] = None,
        sort_order: Optional[Union[str, WorkspaceSortOrder]] = None,
        max_items: Optional[int] = None,
        page_size: Optional[int] = None,
    ) -> ResultIterator[Workspace]:
        """List workspaces with optional filters.

        Args:
            state_filter: List of states to include. May be WorkspaceState enums or case-insensitive strings.
                         If None, defaults to non-terminated states.
            tags_filter: Filter by tags. Dict mapping tag keys to lists of values.
                        Tags with the same key are ORed, different keys are ANDed.
            include_config: If True, fetch full config for each workspace (expensive, makes multiple API calls).
                           Defaults to False for efficiency. Set to True when full config is needed.
            sort_field: Field to sort by. Defaults to status (active first) then created_at (desc).
            sort_order: Sort order (ASC or DESC). Defaults to appropriate order for sort_field.
        """
        MAX_PAGE_SIZE = 100

        if page_size is not None and not (1 <= page_size <= MAX_PAGE_SIZE):
            raise ValueError(f"page_size must be between 1 and {MAX_PAGE_SIZE}, inclusive.")

        # Resolve cloud and project to IDs
        cloud_id = self.client.get_cloud_id(cloud_name=cloud) if cloud else None
        project_id = (
            self.client.get_project_id(parent_cloud_id=cloud_id, name=project) if project else None
        )

        # Normalize state filter
        # Backend expects SessionState enum values as strings
        normalized_states = _normalize_state_filter_to_backend(state_filter)

        # Convert tags_filter dict to backend format (list of "key:value" strings)
        tag_filter_list: Optional[List[str]] = None
        if tags_filter:
            tag_filter_list = []
            for key, values in tags_filter.items():
                for value in values:
                    tag_filter_list.append(f"{key}:{value}")

        # Handle single workspace lookup by ID
        if workspace_id is not None:
            workspace = self.client.get_workspace(id=workspace_id)

            if workspace is None:
                # Return empty iterator
                return ResultIterator(
                    page_token=None,
                    max_items=0,
                    fetch_page=lambda _: SimpleNamespace(
                        results=[],
                        metadata=SimpleNamespace(next_paging_token=None),
                    ),
                    parse_fn=None,
                )

            # Return single-item iterator
            summary = self._to_workspace(workspace, include_config=include_config)
            return ResultIterator(
                page_token=None,
                max_items=1,
                fetch_page=lambda token: SimpleNamespace(
                    results=[summary] if token is None else [],
                    metadata=SimpleNamespace(next_paging_token=None),
                ),
                parse_fn=None,
            )

        # Handle paginated list
        def _fetch_page(token: Optional[str]) -> SimpleNamespace:
            # Use internal API client directly as there's no interface method for list_workspaces yet
            response = self.client._internal_api_client.list_workspaces_api_v2_experimental_workspaces_get(  # noqa: SLF001
                project_id=project_id,
                cloud_id=cloud_id,
                # `--name` is documented as a substring filter, so route it to the
                # backend `name_contains` (ILIKE) param, not the exact `name` param.
                name_contains=name,
                creator_id=creator_id,
                state_filter=normalized_states,
                tag_filter=tag_filter_list,
                sort_field=sort_field,
                sort_order=sort_order,
                count=page_size or 50,
                paging_token=token,
            )

            results = response.results if response.results else []
            next_token = response.metadata.next_paging_token if response.metadata else None

            return SimpleNamespace(
                results=results,
                metadata=SimpleNamespace(next_paging_token=next_token),
            )

        return ResultIterator(
            page_token=None,
            max_items=max_items,
            fetch_page=_fetch_page,
            parse_fn=lambda ws: self._to_workspace(ws, include_config=include_config),
        )

    def add_tags(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        tags: Dict[str, str],
    ) -> None:
        """Upsert (add/update) tag key/value pairs for a workspace."""
        if not tags:
            raise ValueError("At least one tag must be provided.")

        if id is not None:
            resource_id = id
        else:
            if name is None and not self.client.inside_workspace():
                raise ValueError(
                    "Either 'id' or 'name' must be provided when running outside of a workspace."
                )
            model = self._resolve_to_workspace_model(
                id=id, name=name, cloud=cloud, project=project
            )
            resource_id = model.id  # type: ignore

        self.client.upsert_resource_tags(ResourceTagResourceType.WORKSPACE, resource_id, tags)

    def remove_tags(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
        keys: List[str],
    ) -> None:
        """Remove tag keys from a workspace."""
        if not keys:
            raise ValueError("At least one tag key must be provided.")

        if id is not None:
            resource_id = id
        else:
            if name is None and not self.client.inside_workspace():
                raise ValueError(
                    "Either 'id' or 'name' must be provided when running outside of a workspace."
                )
            model = self._resolve_to_workspace_model(
                id=id, name=name, cloud=cloud, project=project
            )
            resource_id = model.id  # type: ignore

        self.client.delete_resource_tags(ResourceTagResourceType.WORKSPACE, resource_id, keys)

    def list_tags(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        project: Optional[str] = None,
    ) -> Dict[str, str]:
        """List tags for a workspace as a key/value mapping."""
        if id is not None:
            resource_id = id
        else:
            model = self._resolve_to_workspace_model(
                id=id, name=name, cloud=cloud, project=project
            )
            resource_id = model.id  # type: ignore

        records = self.client.list_resource_tags(ResourceTagResourceType.WORKSPACE, resource_id)
        return {r.key: r.value for r in records if r and r.key is not None}


def _normalize_state_filter_to_backend(
    states: Optional[Union[List[WorkspaceState], List[str]]],
) -> Optional[List[str]]:
    """Normalize frontend WorkspaceState filter to backend SessionState values.

    Maps frontend WorkspaceState enums to their corresponding backend SessionState values.
    None or empty list: no filtering (includes all states).
    """
    # Map WorkspaceState to backend SessionState values
    WORKSPACE_TO_SESSION_STATES: Dict[WorkspaceState, List[str]] = {
        WorkspaceState.STARTING: [
            "StartingUp",
            "AwaitingStartup",
            "AwaitingFileMounts",
        ],
        WorkspaceState.RUNNING: ["Running"],
        WorkspaceState.UPDATING: ["Updating"],
        WorkspaceState.TERMINATING: ["Stopping", "Terminating"],
        WorkspaceState.TERMINATED: ["Stopped", "Terminated"],
        WorkspaceState.ERRORED: [
            "UpdatingErrored",
            "StartupErrored",
            "TerminatingErrored",
            "StoppingErrored",
        ],
        WorkspaceState.UNKNOWN: [],
    }

    # None or empty list means no filtering
    if states is None or len(states) == 0:
        return None

    backend_states: List[str] = []
    for s in states:
        if isinstance(s, WorkspaceState):
            backend_states.extend(WORKSPACE_TO_SESSION_STATES.get(s, []))
        elif isinstance(s, str):
            backend_states.append(s)
        else:
            raise TypeError(
                f"'state_filter' entries must be WorkspaceState or str, got {type(s).__name__}"
            )
    return backend_states if backend_states else None
