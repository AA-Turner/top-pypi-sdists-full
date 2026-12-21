import datetime
import json
from typing import Any, Dict, List, Optional, Tuple, cast
from urllib.parse import quote

from packaging.version import Version
from typing_extensions import Unpack

from novita_sandbox.core.api import SandboxCreateResponse, handle_api_exception
from novita_sandbox.core.api.client.api.sandboxes import (
    delete_sandboxes_sandbox_id,
    get_sandboxes_sandbox_id,
    post_sandboxes,
    post_sandboxes_sandbox_id_connect,
    post_sandboxes_sandbox_id_pause,
    post_sandboxes_sandbox_id_snapshots,
    post_sandboxes_sandbox_id_timeout,
)
from novita_sandbox.core.api.client.api.templates import delete_templates_template_id
from novita_sandbox.core.api.client.models import (
    ConnectSandbox,
    Error,
    NewSandbox,
    PostSandboxesSandboxIDSnapshotsBody,
    PostSandboxesSandboxIDTimeoutBody,
    Sandbox,
    SandboxAutoResumeConfig,
    SandboxVolumeMount as SandboxVolumeMountAPI,
)
from novita_sandbox.core.api.client.types import UNSET
from novita_sandbox.core.api.client_async import get_api_client
from novita_sandbox.core.connection_config import ApiParams, ConnectionConfig
from novita_sandbox.core.compat import raise_if_legacy, should_use_legacy
from novita_sandbox.core.exceptions import (
    SandboxException,
    SandboxNotFoundException,
    TemplateException,
)
from novita_sandbox.core.sandbox.main import SandboxBase
from novita_sandbox.core.sandbox.sandbox_api import (
    SandboxLifecycle,
    legacy_create_network_config,
    normalize_lifecycle,
    McpServer,
    SandboxInfo,
    SandboxMetrics,
    SandboxNetworkOpts,
    network_config_to_api,
    SandboxQuery,
    SnapshotInfo,
    SandboxQuota,
    SandboxQuotaLimit,
    SandboxQuotaUsage,
    SandboxEventItem,
    SandboxEventsResult,
    SandboxResizeResult,
    SandboxResourceTargets,
    resize_result_from_api,
    resource_targets_to_api,
)
from novita_sandbox.core.sandbox_async.paginator import AsyncSandboxPaginator
from novita_sandbox.core.legacy_api import (
    sandbox_create_response_from_dict,
    sandbox_from_dict,
    sandbox_info_from_dict,
)
from novita_sandbox.core.secret.validation import validate_secret_envs
from novita_sandbox.core.template.types import TemplateInfo


class SandboxApi(SandboxBase):
    @classmethod
    async def _cls_resize(
        cls,
        sandbox_id: str,
        *,
        cpu: Optional[int] = None,
        memory_gib: Optional[float] = None,
        disk_gib: Optional[float] = None,
        **opts: Unpack[ApiParams],
    ) -> SandboxResizeResult:
        targets: SandboxResourceTargets = {}
        if cpu is not None:
            targets["cpu"] = cpu
        if memory_gib is not None:
            targets["memory_gib"] = memory_gib
        if disk_gib is not None:
            targets["disk_gib"] = disk_gib
        body = resource_targets_to_api(targets)
        raise_if_legacy(opts, "Sandbox.resize")
        config = ConnectionConfig(**opts)
        res = (
            await get_api_client(config)
            .get_async_httpx_client()
            .post(
                f"/sandboxes/{sandbox_id}/resize",
                json=body,
            )
        )
        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")
        if res.status_code >= 300:
            raise handle_api_exception(res)
        return resize_result_from_api(res.json())

    @staticmethod
    def list(
        query: Optional[SandboxQuery] = None,
        limit: Optional[int] = None,
        next_token: Optional[str] = None,
        **opts: Unpack[ApiParams],
    ) -> AsyncSandboxPaginator:
        """
        List all running sandboxes.

        :param query: Filter the list of sandboxes by metadata or state, e.g. `SandboxListQuery(metadata={"key": "value"})` or `SandboxListQuery(state=[SandboxState.RUNNING])`
        :param limit: Maximum number of sandboxes to return per page
        :param next_token: Token for pagination

        :return: List of running sandboxes
        """
        return AsyncSandboxPaginator(
            query=query,
            limit=limit,
            next_token=next_token,
            **opts,
        )

    @classmethod
    async def _cls_get_info(
        cls,
        sandbox_id: str,
        **opts: Unpack[ApiParams],
    ) -> SandboxInfo:
        """
        Get the sandbox info.
        :param sandbox_id: Sandbox ID

        :return: Sandbox info
        """
        config = ConnectionConfig(**opts)

        if should_use_legacy(opts):
            api_client = get_api_client(config)
            res = await api_client.get_async_httpx_client().get(
                f"/sandboxes/{sandbox_id}"
            )
            if res.status_code == 404:
                raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")
            if res.status_code >= 300:
                raise handle_api_exception(res)
            return sandbox_info_from_dict(res.json())

        api_client = get_api_client(config)
        res = await get_sandboxes_sandbox_id.asyncio_detailed(
            sandbox_id,
            client=api_client,
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        if res.parsed is None:
            raise Exception("Body of the request is None")

        if isinstance(res.parsed, Error):
            raise SandboxException(f"{res.parsed.message}: Request failed")

        return SandboxInfo._from_sandbox_detail(res.parsed)

    @classmethod
    async def _cls_rotate_token(
        cls, sandbox_id: str, scope: str, **opts: Unpack[ApiParams]
    ) -> str:
        config = ConnectionConfig(**opts)
        client = get_api_client(config).get_async_httpx_client()
        res = await client.post(
            f"/sandboxes/{quote(sandbox_id, safe='')}/rotate-token",
            json={"scope": scope},
        )
        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")
        if res.status_code >= 300:
            raise handle_api_exception(res)

        try:
            data = res.json()
        except ValueError:
            raise SandboxException("Invalid token rotation response") from None
        token = data.get(f"{scope}AccessToken") if isinstance(data, dict) else None
        if not isinstance(token, str) or not token:
            raise SandboxException(f"Missing {scope} access token in rotation response")
        return token

    @classmethod
    async def _cls_kill(
        cls,
        sandbox_id: str,
        **opts: Unpack[ApiParams],
    ) -> bool:
        config = ConnectionConfig(**opts)

        if config.debug:
            # Skip killing the sandbox in debug mode
            return True

        api_client = get_api_client(config)
        res = await delete_sandboxes_sandbox_id.asyncio_detailed(
            sandbox_id,
            client=api_client,
        )

        if res.status_code == 404:
            return False

        if res.status_code >= 300:
            raise handle_api_exception(res)

        return True

    @classmethod
    async def _cls_set_timeout(
        cls,
        sandbox_id: str,
        timeout: int,
        **opts: Unpack[ApiParams],
    ) -> None:
        config = ConnectionConfig(**opts)

        if config.debug:
            # Skip setting the timeout in debug mode
            return

        info = await cls._cls_get_info(sandbox_id, **opts)
        if info.lifecycle and info.lifecycle.get("long_running") is True:
            raise SandboxException("set_timeout is not available for a long-running sandbox")

        api_client = get_api_client(config)
        res = await post_sandboxes_sandbox_id_timeout.asyncio_detailed(
            sandbox_id,
            client=api_client,
            body=PostSandboxesSandboxIDTimeoutBody(timeout=timeout),
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

    @classmethod
    async def _cls_reset(
        cls,
        sandbox_id: str,
        resume: Optional[bool] = None,
        secure: Optional[bool] = None,
        network: Optional[SandboxNetworkOpts] = None,
        timeout: Optional[int] = None,
        allow_public_traffic: Optional[bool] = None,
        **opts: Unpack[ApiParams],
    ) -> bool:
        success, _, _ = await cls._cls_reset_with_tokens(
            sandbox_id=sandbox_id,
            resume=resume,
            secure=secure,
            network=network,
            timeout=timeout,
            allow_public_traffic=allow_public_traffic,
            **opts,
        )
        return success

    @classmethod
    async def _cls_reset_with_tokens(
        cls,
        sandbox_id: str,
        resume: Optional[bool] = None,
        secure: Optional[bool] = None,
        network: Optional[SandboxNetworkOpts] = None,
        timeout: Optional[int] = None,
        allow_public_traffic: Optional[bool] = None,
        **opts: Unpack[ApiParams],
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        config = ConnectionConfig(**opts)

        payload: Dict[str, object] = {
            "resume": True if resume is None else bool(resume),
        }
        if secure is not None:
            payload["secure"] = bool(secure)
        if allow_public_traffic is not None:
            payload["allowPublicTraffic"] = bool(allow_public_traffic)
        elif network is not None:
            payload["network"] = network_config_to_api(network).to_dict()
        if timeout is not None:
            payload["timeout"] = int(timeout)

        api_client = get_api_client(config)
        res = await api_client.get_async_httpx_client().post(
            f"/sandboxes/{sandbox_id}/reset",
            json=payload,
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code == 409:
            return False, None, None

        if res.status_code >= 300:
            raise handle_api_exception(res)

        traffic_access_token = None
        envd_access_token = None
        if getattr(res, "content", b""):
            try:
                data = res.json()
                if isinstance(data, dict):
                    token = data.get("trafficAccessToken")
                    if isinstance(token, str):
                        traffic_access_token = token
                    envd_token = data.get("envdAccessToken")
                    if isinstance(envd_token, str):
                        envd_access_token = envd_token
            except ValueError:
                pass

        return True, traffic_access_token, envd_access_token

    @classmethod
    async def _cls_reset_with_token(
        cls,
        sandbox_id: str,
        resume: Optional[bool] = None,
        secure: Optional[bool] = None,
        network: Optional[SandboxNetworkOpts] = None,
        timeout: Optional[int] = None,
        allow_public_traffic: Optional[bool] = None,
        **opts: Unpack[ApiParams],
    ) -> Tuple[bool, Optional[str]]:
        """Backward-compatible wrapper that drops the envd token."""
        success, traffic_access_token, _ = await cls._cls_reset_with_tokens(
            sandbox_id=sandbox_id,
            resume=resume,
            secure=secure,
            network=network,
            timeout=timeout,
            allow_public_traffic=allow_public_traffic,
            **opts,
        )
        return success, traffic_access_token

    @classmethod
    async def _cls_set_network(
        cls,
        sandbox_id: str,
        allow_out: Optional[List[str]] = None,
        deny_out: Optional[List[str]] = None,
        **opts: Unpack[ApiParams],
    ) -> None:
        raise_if_legacy(opts, "Sandbox.set_network")

        config = ConnectionConfig(**opts)
        body: Dict[str, Any] = {}
        if allow_out is not None:
            body["allowOut"] = allow_out
        if deny_out is not None:
            body["denyOut"] = deny_out

        api_client = get_api_client(config)
        res = await api_client.get_async_httpx_client().put(
            f"/sandboxes/{sandbox_id}/network",
            json=body,
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

    @classmethod
    async def _cls_clone_sandboxes(
        cls,
        sandbox_id: str,
        count: int = 1,
        node_id: Optional[str] = None,
        strict: bool = False,
        timeout: Optional[int] = None,
        **opts: Unpack[ApiParams],
    ) -> Dict[str, Any]:
        """
        Low-level async clone API call. Returns minimal info needed to construct SDK instances.
        """
        config = ConnectionConfig(**opts)

        body: Dict[str, Any] = {
            "count": count,
            "strict": strict,
        }
        if node_id:
            body["nodeID"] = node_id
        if timeout is not None:
            body["timeout"] = timeout

        user_specified_timeout = (
            "request_timeout" in opts and opts.get("request_timeout") is not None
        )
        effective_timeout = config.request_timeout if user_specified_timeout else 300.0

        api_client = get_api_client(config)
        res = await api_client.get_async_httpx_client().post(
            f"/sandboxes/{sandbox_id}/clone",
            json=body,
            timeout=effective_timeout,
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        try:
            data = res.json() or {}
        except Exception as exc:
            raise SandboxException("Clone response data is invalid") from exc

        sandboxes = []
        for sb in data.get("sandboxes") or []:
            sandbox_id_full = sb.get("sandboxID")
            if config.is_legacy_domain and sb.get("clientID"):
                sandbox_id_full = f"{sandbox_id_full}-{sb.get('clientID')}"
            sandboxes.append(
                {
                    "sandbox_id": sandbox_id_full,
                    "envd_version": sb.get("envdVersion"),
                    "envd_access_token": sb.get("envdAccessToken"),
                    "traffic_access_token": sb.get("trafficAccessToken"),
                }
            )

        return {
            "sandboxes": sandboxes,
            "snapshot_template_id": data.get("snapshotTemplateId"),
        }

    @classmethod
    async def _cls_mount_volume(
        cls,
        sandbox_id: str,
        name: str,
        path: str,
        **opts: Unpack[ApiParams],
    ):
        raise_if_legacy(opts, "Sandbox.mount_volume")

        config = ConnectionConfig(**opts)
        api_client = get_api_client(config)
        res = await api_client.get_async_httpx_client().post(
            f"/sandboxes/{sandbox_id}/volume-mounts",
            json={"name": name, "path": path},
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        return res.json()

    @classmethod
    async def _cls_unmount_volume(
        cls,
        sandbox_id: str,
        path: str,
        force: bool = False,
        **opts: Unpack[ApiParams],
    ):
        raise_if_legacy(opts, "Sandbox.unmount_volume")

        config = ConnectionConfig(**opts)
        api_client = get_api_client(config)
        params = {"path": path}
        if force:
            params["force"] = "true"
        res = await api_client.get_async_httpx_client().delete(
            f"/sandboxes/{sandbox_id}/volume-mounts",
            params=params,
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        return res.json()

    @classmethod
    async def _create_sandbox(
        cls,
        template: str,
        timeout: Optional[int],
        auto_pause: Optional[bool],
        allow_internet_access: bool,
        metadata: Optional[Dict[str, str]],
        env_vars: Optional[Dict[str, str]],
        secure: Optional[bool],
        mcp: Optional[McpServer] = None,
        network: Optional[SandboxNetworkOpts] = None,
        secret_envs: Optional[Dict[str, str]] = None,
        lifecycle: Optional[SandboxLifecycle] = None,
        volume_mounts: Optional[List[SandboxVolumeMountAPI]] = None,
        node_id: Optional[str] = None,
        resources: Optional[SandboxResourceTargets] = None,
        **opts: Unpack[ApiParams],
    ) -> SandboxCreateResponse:
        secure = True if secure is None else bool(secure)
        config = ConnectionConfig(**opts)
        resources_body = (
            resource_targets_to_api(resources) if resources is not None else None
        )
        resolved_lifecycle = normalize_lifecycle(lifecycle, timeout, metadata, auto_pause)
        long_running = resolved_lifecycle["longRunning"]
        timeout = resolved_lifecycle.get("timeout")

        if should_use_legacy(opts):
            if mcp is not None:
                raise_if_legacy(opts, "AsyncSandbox.create mcp")
            legacy_network = legacy_create_network_config(network)
            if secret_envs:
                raise_if_legacy(opts, "AsyncSandbox.create secret_envs")
            if volume_mounts:
                raise_if_legacy(opts, "AsyncSandbox.create volume_mounts")

            body: Dict[str, Any] = {
                "templateID": template,
                "autoPause": resolved_lifecycle["onTimeout"] == "pause",
                "metadata": {
                    **(metadata or {}),
                    **({"long_running": str(long_running).lower()} if long_running or "long_running" in (metadata or {}) else {}),
                    **({"idle_timeout": str(resolved_lifecycle["idleTimeout"])} if "idleTimeout" in resolved_lifecycle else {}),
                    **({"auto_resume": "true"} if resolved_lifecycle["autoResume"] else {}),
                },
                **({} if long_running else {"timeout": timeout}),
                "envVars": env_vars or {},
                "secure": secure,
                "allowInternetAccess": allow_internet_access,
                **({"network": legacy_network} if legacy_network is not None else {}),
            }
            if node_id:
                body["nodeID"] = node_id
            if resources_body is not None:
                raise_if_legacy(opts, "Sandbox.create resources")

            api_client = get_api_client(config)
            res = await api_client.get_async_httpx_client().post(
                "/sandboxes", json=body
            )
            if res.status_code >= 300:
                raise handle_api_exception(res)

            data = res.json()
            if Version(data.get("envdVersion", "0")) < Version("0.1.0"):
                await SandboxApi._cls_kill(data.get("sandboxID", ""), **opts)
                raise TemplateException(
                    "You need to update the template to use the new SDK. "
                    "You can do this by running `novita-sandbox-cli template build` in the directory with the template."
                )
            return sandbox_create_response_from_dict(data)

        body = NewSandbox(
            template_id=template,
            auto_pause=resolved_lifecycle["onTimeout"] == "pause",
            auto_resume=(
                SandboxAutoResumeConfig(enabled=resolved_lifecycle["autoResume"])
                if resolved_lifecycle["onTimeout"] == "pause" else UNSET
            ),
            long_running=long_running,
            idle_timeout=resolved_lifecycle.get("idleTimeout", UNSET),
            metadata={key: value for key, value in (metadata or {}).items() if key not in ("long_running", "idle_timeout", "auto_resume")},
            timeout=timeout if timeout is not None else UNSET,
            env_vars=env_vars or {},
            secure=secure,
            mcp=cast(Any, mcp) or UNSET,
            allow_internet_access=allow_internet_access,
            network=network_config_to_api(network) if network else UNSET,
            volume_mounts=volume_mounts if volume_mounts else UNSET,
        )
        validated_secret_envs = validate_secret_envs(secret_envs, env_vars)
        if validated_secret_envs:
            body.additional_properties["secrets"] = validated_secret_envs
        if node_id:
            body.additional_properties["nodeID"] = node_id

        api_client = get_api_client(config)
        if resources_body is not None:
            body_dict = body.to_dict()
            body_dict["resources"] = resources_body
            # The backend allows six minutes for a resource-aware create, so
            # that is the default; an explicit request_timeout still wins.
            user_specified_timeout = (
                "request_timeout" in opts and opts.get("request_timeout") is not None
            )
            effective_timeout = (
                config.request_timeout if user_specified_timeout else 360.0
            )
            res = await api_client.get_async_httpx_client().post(
                "/sandboxes/custom",
                json=body_dict,
                timeout=effective_timeout,
            )
            if res.status_code >= 300:
                raise handle_api_exception(res)
            data = res.json()
            if Version(data.get("envdVersion", "0")) < Version("0.1.0"):
                await SandboxApi._cls_kill(data.get("sandboxID", ""))
                raise TemplateException(
                    "You need to update the template to use the new SDK. "
                    "You can do this by running `novita-sandbox-cli template build` in the directory with the template."
                )
            return sandbox_create_response_from_dict(data)

        res = await post_sandboxes.asyncio_detailed(
            body=body,
            client=api_client,
        )

        if res.status_code >= 300:
            raise handle_api_exception(res)

        if res.parsed is None:
            raise Exception("Body of the request is None")

        if isinstance(res.parsed, Error):
            raise SandboxException(f"{res.parsed.message}: Request failed")

        if Version(res.parsed.envd_version) < Version("0.1.0"):
            await SandboxApi._cls_kill(res.parsed.sandbox_id)
            raise TemplateException(
                "You need to update the template to use the new SDK. "
                "You can do this by running `novita-sandbox-cli template build` in the directory with the template."
            )

        domain = res.parsed.domain if isinstance(res.parsed.domain, str) else None
        envd_token = (
            res.parsed.envd_access_token
            if isinstance(res.parsed.envd_access_token, str)
            else None
        )
        traffic_token = (
            res.parsed.traffic_access_token
            if isinstance(res.parsed.traffic_access_token, str)
            else None
        )

        return SandboxCreateResponse(
            sandbox_id=res.parsed.sandbox_id,
            sandbox_domain=domain,
            envd_version=res.parsed.envd_version,
            envd_access_token=envd_token,
            traffic_access_token=traffic_token,
        )

    @classmethod
    async def _cls_get_metrics(
        cls,
        sandbox_id: str,
        start: Optional[datetime.datetime] = None,
        end: Optional[datetime.datetime] = None,
        **opts: Unpack[ApiParams],
    ) -> List[SandboxMetrics]:
        """
        Get the metrics of the sandbox specified by sandbox ID.

        :param sandbox_id: Sandbox ID
        :param start: Start time for the metrics, defaults to the start of the sandbox
        :param end: End time for the metrics, defaults to the current time

        :return: List of sandbox metrics containing CPU, memory and disk usage information
        """
        config = ConnectionConfig(**opts)

        if config.debug:
            # Skip getting the metrics in debug mode
            return []

        api_client = get_api_client(config)
        params = {}
        timestamp_multiplier = 1000 if should_use_legacy(opts) else 1
        if start:
            params["start"] = int(start.timestamp() * timestamp_multiplier)
        if end:
            params["end"] = int(end.timestamp() * timestamp_multiplier)
        res = await api_client.get_async_httpx_client().get(
            f"/sandboxes/{sandbox_id}/metrics",
            params=params,
        )

        if res.status_code >= 300:
            raise handle_api_exception(res)

        data = res.json()
        if data is None:
            return []

        if should_use_legacy(opts):
            for metric in data:
                if "memTotalMiB" in metric:
                    mem_total_mib = metric["memTotalMiB"]
                    if isinstance(mem_total_mib, (int, float)):
                        metric["memTotal"] = mem_total_mib * 1024 * 1024
                if "memUsedMiB" in metric:
                    mem_used_mib = metric["memUsedMiB"]
                    if isinstance(mem_used_mib, (int, float)):
                        metric["memUsed"] = mem_used_mib * 1024 * 1024

        return [SandboxMetrics.from_dict(metric) for metric in data]

    @classmethod
    async def _cls_create_snapshot(
        cls,
        sandbox_id: str,
        **opts: Unpack[ApiParams],
    ) -> SnapshotInfo:
        raise_if_legacy(opts, "AsyncSandbox.create_snapshot")

        config = ConnectionConfig(**opts)

        api_client = get_api_client(config)
        res = await post_sandboxes_sandbox_id_snapshots.asyncio_detailed(
            sandbox_id,
            client=api_client,
            body=PostSandboxesSandboxIDSnapshotsBody(),
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        if res.parsed is None:
            raise SandboxException("Body of the request is None")

        if isinstance(res.parsed, Error):
            raise SandboxException(f"{res.parsed.message}: Request failed")

        return SnapshotInfo(snapshot_id=res.parsed.snapshot_id)

    @classmethod
    async def _cls_commit(
        cls,
        sandbox_id: str,
        alias: Optional[str] = None,
        **opts: Unpack[ApiParams],
    ) -> TemplateInfo:
        config = ConnectionConfig(**opts)
        api_client = get_api_client(config)
        body = {"alias": alias} if alias else {}
        res = await api_client.get_async_httpx_client().post(
            f"/sandboxes/{sandbox_id}/commit",
            json=body,
        )
        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")
        if res.status_code >= 300:
            raise handle_api_exception(res)
        return TemplateInfo.from_dict(res.json())

    @classmethod
    async def _cls_delete_snapshot(
        cls,
        snapshot_id: str,
        **opts: Unpack[ApiParams],
    ) -> bool:
        config = ConnectionConfig(**opts)

        api_client = get_api_client(config)
        res = await delete_templates_template_id.asyncio_detailed(
            snapshot_id,
            client=api_client,
        )

        if res.status_code == 404:
            return False

        if res.status_code >= 300:
            raise handle_api_exception(res)

        return True

    @classmethod
    async def _cls_pause(
        cls,
        sandbox_id: str,
        sync: bool = False,
        **opts: Unpack[ApiParams],
    ) -> str:
        config = ConnectionConfig(**opts)

        api_client = get_api_client(config)
        if should_use_legacy(opts):
            res = await api_client.get_async_httpx_client().post(
                f"/sandboxes/{sandbox_id}/pause",
                json={"sync": sync},
            )
        else:
            res = await post_sandboxes_sandbox_id_pause.asyncio_detailed(
                sandbox_id,
                client=api_client,
            )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Sandbox {sandbox_id} not found")

        if res.status_code == 409:
            return sandbox_id

        if res.status_code >= 300:
            raise handle_api_exception(res)

        if not should_use_legacy(opts) and isinstance(res.parsed, Error):
            raise SandboxException(f"{res.parsed.message}: Request failed")

        return sandbox_id

    @classmethod
    async def _cls_connect(
        cls,
        sandbox_id: str,
        timeout: Optional[int] = None,
        secure: Optional[bool] = None,
        network: Optional[SandboxNetworkOpts] = None,
        allow_public_traffic: Optional[bool] = None,
        **opts: Unpack[ApiParams],
    ) -> Sandbox:
        timeout = timeout if timeout is not None else SandboxBase.default_sandbox_timeout
        # Sandbox is not running, resume it
        config = ConnectionConfig(
            **{
                key: value
                for key, value in opts.items()
                if key not in {"secure", "network", "allow_public_traffic"}
            }
        )
        if should_use_legacy(opts):
            api_client = get_api_client(config)
            payload: Dict[str, object] = {"autoPause": False}
            if secure is not None:
                payload["secure"] = bool(secure)
            if timeout is not None:
                payload["timeout"] = timeout
            if allow_public_traffic is not None:
                payload["allowPublicTraffic"] = bool(allow_public_traffic)
            elif network is not None:
                payload["network"] = network_config_to_api(network).to_dict()
            res = await api_client.get_async_httpx_client().post(
                f"/sandboxes/{sandbox_id}/connect",
                json=payload,
            )
            if res.status_code == 404:
                raise SandboxNotFoundException(f"Paused sandbox {sandbox_id} not found")
            if res.status_code >= 300:
                raise handle_api_exception(res)
            return sandbox_from_dict(res.json())

        api_client = get_api_client(
            config,
            headers={
                "Novita-Sandbox-Id": sandbox_id,
                "Novita-Sandbox-Port": str(config.envd_port),
            },
        )
        body = ConnectSandbox(
            timeout=timeout if timeout is not None else UNSET,
            secure=bool(secure) if secure is not None else UNSET,
        )
        if allow_public_traffic is not None:
            body.allow_public_traffic = bool(allow_public_traffic)
        elif network is not None:
            body.network = network_config_to_api(network)

        res = await post_sandboxes_sandbox_id_connect.asyncio_detailed(
            sandbox_id,
            client=api_client,
            body=body,
        )

        if res.status_code == 404:
            raise SandboxNotFoundException(f"Paused sandbox {sandbox_id} not found")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        # Check if res.parse is Error
        if isinstance(res.parsed, Error):
            raise SandboxException(f"{res.parsed.message}: Request failed")

        if res.parsed is None:
            raise SandboxException("Body of the request is None")

        return res.parsed

    @classmethod
    async def _cls_get_quota(
        cls,
        **opts: Unpack[ApiParams],
    ) -> SandboxQuota:
        raise_if_legacy(opts, "AsyncSandbox.get_quota")
        config = ConnectionConfig(**opts)
        api_client = get_api_client(config)
        res = await api_client.get_async_httpx_client().get("/sandboxes/quota")

        if res.status_code >= 300:
            raise handle_api_exception(res)

        data = json.loads(res.content)
        limit_data = data.get("limit") or {}
        usage_data = data.get("usage") or {}
        return SandboxQuota(
            limit=SandboxQuotaLimit(
                concurrent_instances=limit_data.get("concurrentInstances", 0),
                concurrent_vcpu=limit_data.get("concurrentVcpu", 0),
                concurrent_ram_mb=limit_data.get("concurrentRamMb", 0),
                max_length_hours=limit_data.get("maxLengthHours", 0),
                disk_mb=limit_data.get("diskMb", 0),
                max_vcpu=limit_data.get("maxVcpu", 0),
                max_ram_mb=limit_data.get("maxRamMb", 0),
            ),
            usage=SandboxQuotaUsage(
                concurrent_instances=usage_data.get("concurrentInstances", 0),
                concurrent_vcpu=usage_data.get("concurrentVcpu", 0),
                concurrent_ram_mb=usage_data.get("concurrentRamMb", 0),
            ),
        )

    @classmethod
    async def _cls_get_events(
        cls,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        sandbox_id: Optional[str] = None,
        template_id: Optional[str] = None,
        events: Optional[str] = None,
        state: Optional[str] = None,
        order_asc: Optional[bool] = None,
        offset: Optional[int] = None,
        limit: Optional[int] = None,
        **opts: Unpack[ApiParams],
    ) -> SandboxEventsResult:
        config = ConnectionConfig(**opts)
        api_client = get_api_client(config)
        params: Dict[str, Any] = {}
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        if sandbox_id is not None:
            params["sandboxID"] = sandbox_id
        if template_id is not None:
            params["templateID"] = template_id
        if events is not None:
            params["events"] = events
        if state is not None:
            params["state"] = state
        if order_asc is not None:
            params["orderAsc"] = order_asc
        if offset is not None:
            params["offset"] = offset
        if limit is not None:
            params["limit"] = limit

        res = await api_client.get_async_httpx_client().get(
            "/sandboxes/events",
            params=params,
        )

        if res.status_code >= 300:
            raise handle_api_exception(res)

        data = json.loads(res.content)
        return SandboxEventsResult(
            items=[
                SandboxEventItem(
                    event_id=item.get("eventID", ""),
                    record_at=item.get("recordAt", 0),
                    template_id=item.get("templateID", ""),
                    template_name=item.get("templateName", ""),
                    sandbox_id=item.get("sandboxID", ""),
                    event_name=item.get("eventName", ""),
                    state=item.get("state", ""),
                    error_msg=item.get("errorMsg", ""),
                    status_code=item.get("statusCode", 0),
                )
                for item in data.get("items", [])
            ],
            total=data.get("total", 0),
            has_more=data.get("hasMore", False),
        )
