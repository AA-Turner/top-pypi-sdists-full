import asyncio
import contextlib
import logging
import copy
from time import sleep, time
from typing import Any, Dict, Optional, Union

from anyscale.api import configure_tcp_keepalive
from anyscale.sdk.anyscale_client.models.production_job import ProductionJob
from anyscale.sdk.anyscale_client.models.ha_job_states import HaJobStates
from anyscale.utils.extra_headers_util import apply_extra_headers, get_extra_headers
from anyscale.utils.proxy_util import get_proxy_config
from anyscale.utils.rate_limit_retry_util import build_rate_limit_retry
from anyscale.utils.runtime_env import upload_and_rewrite_working_dir
from anyscale.utils.ssl_ca_cert_util import get_ssl_ca_cert_from_env
from anyscale.sdk import anyscale_client
from anyscale.sdk.anyscale_client.api.default_api import DefaultApi
from anyscale.version import __version__ as version
from anyscale.sdk.anyscale_client.models.create_cluster_environment import (
    CreateClusterEnvironment,
)
from anyscale.sdk.anyscale_client.models.create_byod_cluster_environment import (
    CreateBYODClusterEnvironment,
)
from anyscale.sdk.anyscale_client.models.cluster import Cluster

from anyscale.sdk.anyscale_client.models.cluster_environment_build import (
    ClusterEnvironmentBuild,
)
import anyscale.shared_anyscale_utils.conf as shared_anyscale_conf
from anyscale.shared_anyscale_utils.headers import RequestHeaders
from anyscale.cli_logger import BlockLogger, StringLogger, pad_string
from anyscale.util import get_endpoint
from anyscale.authenticate import AuthenticationBlock
from anyscale_client.models import ClusterEnvironmentBuildStatus
from anyscale.utils.ray_version_utils import get_correct_name_for_base_image_name

logger = logging.getLogger(__file__)


def _upload_and_rewrite_working_dir_in_create_production_job(create_production_job):
    """
    If a local working_dir and upload_path are specified, this method
    will upload the working_dir and rewrites the working_dir to the remote uri.

    Please note that this method mutates the model in-place.
    """
    if create_production_job.config is not None:
        runtime_env = None
        if isinstance(create_production_job.config, dict):
            runtime_env = create_production_job.config.get("runtime_env")
        elif hasattr(create_production_job.config, "runtime_env"):
            runtime_env = create_production_job.config.runtime_env
        if runtime_env is not None:
            new_runtime_env = upload_and_rewrite_working_dir(runtime_env)
            if isinstance(create_production_job.config, dict):
                create_production_job.config["runtime_env"] = new_runtime_env
            elif hasattr(create_production_job.config, "runtime_env"):
                create_production_job.config.runtime_env = new_runtime_env


def _upload_and_rewrite_working_dir_ray_serve_config(
    ray_serve_config: Optional[Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    """
    If a local working_dir and upload_path are specified, this method
    will upload the working_dir and rewrites the working_dir to the remote uri.

    Please note that this method returns the new ray_serve_config.
    """
    if not ray_serve_config:
        return ray_serve_config
    res = copy.deepcopy(ray_serve_config)
    if isinstance(res, dict):
        if "applications" in res:
            for ray_serve_app_config in res["applications"]:
                runtime_env = ray_serve_app_config.get("runtime_env")
                if runtime_env is not None:
                    new_runtime_env = upload_and_rewrite_working_dir(runtime_env)
                    ray_serve_app_config["runtime_env"] = new_runtime_env
        else:
            runtime_env = res.get("runtime_env")
            if runtime_env is not None:
                new_runtime_env = upload_and_rewrite_working_dir(runtime_env)
                res["runtime_env"] = new_runtime_env
    return res


def _is_create_byod_cluster_environment(obj: Any) -> bool:
    """
    Returns True if the object's config_json has "docker_image" set.
    The object can be either a dictionary or an object with "config_json"
    as an attribute.
    """
    config_json = None
    if isinstance(obj, dict):
        config_json = obj.get("config_json")
    else:
        config_json = getattr(obj, "config_json", None)
    return isinstance(config_json, dict) and "docker_image" in config_json


# Build states that are in progress
IN_PROGRESS_BUILD_STATES = [
    ClusterEnvironmentBuildStatus.IN_PROGRESS,
    ClusterEnvironmentBuildStatus.PENDING,
]


class AnyscaleSDKDeprecationError(Exception):
    """Raised when a deprecated AnyscaleSDK method is called."""

    pass


class AnyscaleSDK(DefaultApi):  # type: ignore
    def __init__(
        self,
        auth_token: Optional[str] = None,
        host: Optional[str] = None,
    ):
        # Default to production rather than the deploy-environment host the CLI would pick.
        if host is None:
            host = shared_anyscale_conf.get_host(default="https://api.anyscale.com")

        # Automatically convert anyscale host to host for anyscale external api
        if host.startswith("https://console."):
            host = host.replace("console.", "api.", 1)

        # Automatically convert anyscale host to host for anyscale external api (premerge)
        if host.startswith("https://ci-"):
            host = host.rstrip("/") + "/ext"

        # Adds base path "v0" for API endpoints
        endpoint_url = host.rstrip("/") + "/v0"
        configuration = anyscale_client.Configuration(host=endpoint_url)
        configuration.proxy, configuration.proxy_headers = get_proxy_config(configuration.host)
        configuration.ssl_ca_cert = get_ssl_ca_cert_from_env()
        configuration.connection_pool_maxsize = 100
        configuration.retries = build_rate_limit_retry()
        if auth_token is None:
            auth_token, _ = AuthenticationBlock._load_credentials()
        api_client = anyscale_client.ApiClient(
            configuration, cookie=f"cli_token={auth_token}"
        )
        configure_tcp_keepalive(api_client)
        api_client.set_default_header(RequestHeaders.CLIENT, "SDK")
        api_client.set_default_header(RequestHeaders.CLIENT_VERSION, version)
        apply_extra_headers(api_client, get_extra_headers())

        self.log: BlockLogger = BlockLogger()
        self._auth_token = auth_token

        super(AnyscaleSDK, self).__init__(api_client)

    def build_cluster_environment(
        self,
        create_cluster_environment: Union[
            CreateClusterEnvironment, CreateBYODClusterEnvironment
        ],
        poll_rate_seconds: int = 15,
        timeout_seconds: Optional[int] = None,
        log_output: bool = False,
    ) -> Optional[ClusterEnvironmentBuild]:
        """
        Creates a new Cluster Environment and waits for build to complete.

        If a Cluster Environment with the same name already exists, this will
        create an updated build of that environment.

        Args:
            create_cluster_environment - CreateClusterEnvironment object
            poll_rate_seconds - seconds to wait when polling build operation status; defaults to 15
            timeout_seconds - maximum number of seconds to wait for build operation to complete before timing out; defaults to no timeout

        Returns:
            Newly created ClusterEnvironmentBuild object

        Raises:
            Exception if building Cluster Environment failed or timed out
        """

        self.log.log_output = log_output
        cluster_environments = self.search_cluster_environments(
            {
                "name": {"equals": create_cluster_environment.name},
                "paging": {"count": 1},
            }
        ).results

        if not cluster_environments:
            self.log.info(
                f"Creating new cluster environment {create_cluster_environment.name}"
            )
            if _is_create_byod_cluster_environment(create_cluster_environment):
                cluster_environment = self.create_byod_cluster_environment(
                    create_cluster_environment
                ).result
            else:
                base_image_name = create_cluster_environment.config_json['base_image']
                correct_base_image_name = get_correct_name_for_base_image_name(base_image_name)
                if base_image_name != correct_base_image_name: # We need to make sure base_image_name after ray 2.7.0, before 2.8.0 have a optimized suffix
                    self.log.error(f"Starting from Ray version 2.7.0 and before version 2.8.0, you might be required to include the suffix 'optimized' in the base_image name for that specific Ray version. Try using {self.log.highlight(correct_base_image_name)}")
                    return  # type: ignore
                cluster_environment = self.create_cluster_environment(
                    create_cluster_environment
                ).result
            build = self.list_cluster_environment_builds(
                cluster_environment.id
            ).results[0]
            build_operation_id = build.id
        else:
            self.log.info(
                f"Building new revision of cluster environment {create_cluster_environment.name}"
            )
            cluster_environment = cluster_environments[0]
            if _is_create_byod_cluster_environment(create_cluster_environment):
                build = self.create_byod_cluster_environment_build(
                    {
                        "cluster_environment_id": cluster_environment.id,
                        "config_json": create_cluster_environment.config_json,
                    }
                ).result
            else:
                base_image_name = create_cluster_environment.config_json['base_image']
                correct_base_image_name = get_correct_name_for_base_image_name(base_image_name)
                if base_image_name != correct_base_image_name: # We need to make sure base_image_name after ray 2.7.0, before 2.8.0 have a optimized suffix
                    self.log.error(f"Starting from Ray version 2.7.0 and before version 2.8.0, you might be required to include the suffix 'optimized' in the base_image name for that specific Ray version. Try using {self.log.highlight(correct_base_image_name)}")
                    return  # type: ignore
                build = self.create_cluster_environment_build(
                    {
                        "cluster_environment_id": cluster_environment.id,
                        "config_json": create_cluster_environment.config_json,
                    }
                ).result
            build_operation_id = build.id

        build = self._wait_for_cluster_environment_build_operation(
            build_operation_id, poll_rate_seconds, timeout_seconds, log_output
        )
        self.log.close_block()

        block_label = "BuildDetails"
        self.log.open_block(block_label=block_label, block_title="Build Details")
        with self.log.indent():
            pad_len = len("Name:")
            self.log.info(
                pad_string("Name:", pad_len),
                BlockLogger.highlight(f"{create_cluster_environment.name}:{build.revision}"),
                block_label=block_label
            )
            self.log.info(
                pad_string("ID:", pad_len),
                BlockLogger.highlight(build.id),
                block_label=block_label
            )
        return build

    def _wait_for_cluster_environment_build_operation(
        self,
        operation_id: str,
        poll_rate_seconds: int = 15,
        timeout_seconds: Optional[int] = None,
        log_output: bool = False,
    ) -> ClusterEnvironmentBuild:
        """
        Waits for a Cluster Environment Build operation to complete.

        Args:
            operation_id - ID of the Cluster Environment Build operation
            poll_rate_seconds - seconds to wait when polling build operation status; defaults to 15
            timeout_seconds - maximum number of seconds to wait for build operation to complete before timing out; defaults to no timeout

        Returns:
            ClusterEnvironmentBuild object

        Raises:
            Exception if building Cluster Environment fails or times out.
        """

        self.log.log_output = log_output
        timeout = time() + timeout_seconds if timeout_seconds else None

        operation = self.get_build(operation_id)
        url = get_endpoint(f"configurations/app-config-details/{operation_id}")
        self.log.info(
            f"Waiting for cluster environment to build. View progress at {url}"
        )
        self.log.info(f"Status: {operation.result.status}")
        while operation.result.status in IN_PROGRESS_BUILD_STATES:
            if timeout and time() > timeout:
                raise Exception(
                    f"Building Cluster Environment timed out after {timeout_seconds} seconds."
                )

            sleep(poll_rate_seconds)
            self.log.info(f"Status: {operation.result.status}")
            operation = self.get_build(operation_id)
        if operation.result.status != ClusterEnvironmentBuildStatus.SUCCEEDED:
            raise Exception(
                f"Failed to build Cluster Environment, you can check the full logs at: {url}."
            )
        else:
            self.log.info("Cluster environment successfully finished building.")
            return self.get_build(operation_id).result

    def wait_for_cluster_operation(
        self,
        operation_id: str,
        poll_rate_seconds: int = 15,
        timeout_seconds: Optional[int] = None,
    ) -> Cluster:
        """
        Waits for a Cluster operation to complete, most commonly used when starting, terminating, or updating a Cluster.

        Args:
            operation_id - ID of the Cluster Operation
            poll_rate_seconds - seconds to wait when polling build operation status; defaults to 15
            timeout_seconds - maximum number of seconds to wait for build operation to complete before timing out; defaults to no timeout

        Returns:
            Cluster object when the operation completes successfully

        Raises:
            Exception if building Cluster operation fails or times out
        """

        timeout = time() + timeout_seconds if timeout_seconds else None

        operation = self.get_cluster_operation(operation_id).result
        while not operation.completed:
            if timeout and time() > timeout:
                raise Exception(
                    f"Cluster start up timed out after {timeout_seconds} seconds."
                )

            sleep(poll_rate_seconds)
            operation = self.get_cluster_operation(operation_id).result

        if operation.result.error:
            raise Exception("Failed to start Cluster", operation.result.error)
        else:
            return super().get_cluster(operation.cluster_id).result

    def fetch_production_job_logs(self, job_id: str) -> str:
        from anyscale.controllers.job_controller import JobController

        """
        Retrieves logs for a job (eg. 'prodjob_123').
        - This will retrieve logs from only the latest job run of the job.

        Args:
            job_id (str): ID of a job

        Returns:
            str: All logs for the job
                (so far, if the job is still running)
        """
        string_logger = StringLogger()
        job_controller = JobController(string_logger, auth_token=self._auth_token)
        job_controller.logs(job_id, no_cluster_journal_events=True)

        return string_logger.out_string

    def create_job(self, create_production_job, **kwargs):
        _upload_and_rewrite_working_dir_in_create_production_job(create_production_job)
        return super().create_job(create_production_job, **kwargs)

    def _rollout_service(self, apply_service_model, **kwargs):
        """
        Internal use only. This was a legacy public SDK method, but is still
        used by ServiceController, so it is kept as a private method rather than
        being removed entirely.

        If a local working_dir and upload_path are specified in ray_serve_config,
        this method uploads the local working_dir to the upload_path and rewrites
        the working_dir in ray_serve_config.
        """
        if isinstance(apply_service_model, dict):
            ray_serve_config = apply_service_model.get("ray_serve_config")
            new_ray_serve_config = _upload_and_rewrite_working_dir_ray_serve_config(
                ray_serve_config
            )
            apply_service_model["ray_serve_config"] = new_ray_serve_config
        elif hasattr(apply_service_model, "ray_serve_config"):
            ray_serve_config = apply_service_model.ray_serve_config
            new_ray_serve_config = _upload_and_rewrite_working_dir_ray_serve_config(
                ray_serve_config
            )
            apply_service_model.ray_serve_config = new_ray_serve_config

        return super().rollout_service(apply_service_model, **kwargs)

    def get_cluster_token(self, project_id: str, cluster_name: str) -> str:
        """
        Retrieves cluster token for a Cluster.
        This cluster token can be used to authenticate Anyscale services (eg: serve, jupyter, grafana)

        Args:
            project_id - ID of the Project the Cluster belongs to
            cluster_name - Name of the Cluster

        Returns
            string containing cluster token

        Raises
            Exception if invalid cluster name
        """
        clusters = super().search_clusters(
            {"project_id": project_id, "name": {"equals": cluster_name}}
        ).results

        if clusters:
            cluster = clusters[0]
        else:
            raise Exception(
                (
                    f"Cluster named {cluster_name} does not exist in Project {project_id} "
                    "or this user does not have read permissions for it."
                )
            )
        cluster_token = cluster.access_token
        return cluster_token

    # =========================================================================
    # Deprecated methods - these raise AnyscaleSDKDeprecationError
    # =========================================================================

    # Cloud
    def get_cloud(self, cloud_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_cloud() is deprecated. "
            "Please use anyscale.cloud.get() instead. "
            "See https://docs.anyscale.com/reference/cloud for details."
        )

    def get_default_cloud(self, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_default_cloud() is deprecated. "
            "Please use anyscale.cloud.get_default() instead. "
            "See https://docs.anyscale.com/reference/cloud for details."
        )

    def search_clouds(self, clouds_query, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.search_clouds() is deprecated. "
            "Please use anyscale.cloud.list() instead. "
            "See https://docs.anyscale.com/reference/cloud for details."
        )

    # Cluster
    def launch_cluster(self, *args, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.launch_cluster() is deprecated. "
            "Please use anyscale.workspace.create() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def launch_cluster_with_new_cluster_environment(self, *args, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.launch_cluster_with_new_cluster_environment() is deprecated. "
            "Please use anyscale.workspace.create() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def create_cluster(self, create_cluster, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_cluster() is deprecated. "
            "Please use anyscale.workspace.create() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def delete_cluster(self, cluster_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.delete_cluster() is deprecated. "
            "No replacement. Deleting a cluster is no longer supported. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def search_clusters(self, clusters_query, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.search_clusters() is deprecated. "
            "Please use anyscale.workspace.list() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def start_cluster(self, cluster_id, start_cluster_options, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.start_cluster() is deprecated. "
            "Please use anyscale.workspace.start() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def terminate_cluster(self, cluster_id, terminate_cluster_options, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.terminate_cluster() is deprecated. "
            "Please use anyscale.workspace.terminate() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    def update_cluster(self, cluster_id, update_cluster, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.update_cluster() is deprecated. "
            "Please use anyscale.workspace.update() instead. "
            "See https://docs.anyscale.com/reference/workspaces for details."
        )

    # Cluster Environment
    def create_byod_cluster_environment_build(self, create_byod_cluster_environment_build, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_byod_cluster_environment_build() is deprecated. "
            "Please use anyscale.image.register() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def create_cluster_environment_build(self, create_cluster_environment_build, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_cluster_environment_build() is deprecated. "
            "Please use anyscale.image.build() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def find_cluster_environment_build_by_identifier(self, identifier, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.find_cluster_environment_build_by_identifier() is deprecated. "
            "Please use anyscale.image.get() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def get_cluster_environment_build(self, cluster_environment_build_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_cluster_environment_build() is deprecated. "
            "Please use anyscale.image.get() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def list_cluster_environment_builds(self, cluster_environment_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.list_cluster_environment_builds() is deprecated. "
            "Please use anyscale.image.list() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def create_byod_cluster_environment(self, create_byod_cluster_environment, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_byod_cluster_environment() is deprecated. "
            "Please use anyscale.image.register() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def create_cluster_environment(self, create_cluster_environment, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_cluster_environment() is deprecated. "
            "Please use anyscale.image.build() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def get_cluster_environment(self, cluster_environment_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_cluster_environment() is deprecated. "
            "Please use anyscale.image.get() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def search_cluster_environments(self, cluster_environments_query, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.search_cluster_environments() is deprecated. "
            "Please use anyscale.image.list() instead. "
            "See https://docs.anyscale.com/reference/image for details."
        )

    def get_default_cluster_environment_build(self, python_version, ray_version, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_default_cluster_environment_build() is deprecated."
        )

    # Compute Config
    def create_cluster_compute(self, create_cluster_compute, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_cluster_compute() is deprecated. "
            "Please use anyscale.compute_config.create() instead. "
            "See https://docs.anyscale.com/reference/compute-config-api for details."
        )

    def delete_cluster_compute(self, cluster_compute_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.delete_cluster_compute() is deprecated. "
            "Please use anyscale.compute_config.archive() instead. "
            "See https://docs.anyscale.com/reference/compute-config-api for details."
        )

    def get_cluster_compute(self, cluster_compute_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_cluster_compute() is deprecated. "
            "Please use anyscale.compute_config.get() instead. "
            "See https://docs.anyscale.com/reference/compute-config-api for details."
        )

    def get_default_cluster_compute(self, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_default_cluster_compute() is deprecated. "
            "Please use anyscale.compute_config.get_default() instead. "
            "See https://docs.anyscale.com/reference/compute-config-api for details."
        )

    def search_cluster_computes(self, cluster_computes_query, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.search_cluster_computes() is deprecated. "
            "Please use anyscale.compute_config.list() instead. "
            "See https://docs.anyscale.com/reference/compute-config-api for details."
        )

    # Other
    def partial_update_organization(self, organization_id, update_organization, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.partial_update_organization() is deprecated."
        )

    def upsert_sso_config(self, create_sso_config, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.upsert_sso_config() is deprecated."
        )

    def upsert_test_sso_config(self, create_sso_config, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.upsert_test_sso_config() is deprecated."
        )

    # Service
    def get_service(self, service_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_service() is deprecated. "
            "Please use anyscale.service.status() instead. "
            "See https://docs.anyscale.com/reference/service-api for details."
        )

    def list_services(self, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.list_services() is deprecated. "
            "Please use anyscale.service.list() instead. "
            "See https://docs.anyscale.com/reference/service-api for details."
        )

    def rollback_service(self, service_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.rollback_service() is deprecated. "
            "Please use anyscale.service.rollback() instead. "
            "See https://docs.anyscale.com/reference/service-api for details."
        )

    def rollout_service(self, apply_service_model, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.rollout_service() is deprecated. "
            "Please use anyscale.service.deploy() instead. "
            "See https://docs.anyscale.com/reference/service-api for details."
        )

    def terminate_service(self, service_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.terminate_service() is deprecated. "
            "Please use anyscale.service.terminate() instead. "
            "See https://docs.anyscale.com/reference/service-api for details."
        )

    # Job
    def create_job(self, create_production_job, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_job() is deprecated. "
            "Please use anyscale.job.submit() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    # def get_production_job(self, production_job_id, **kwargs):
    #     raise AnyscaleSDKDeprecationError(
    #         "AnyscaleSDK.get_production_job() is deprecated. "
    #         "Please use anyscale.job.status() instead."
    #         "See https://docs.anyscale.com/reference/job-api for more details."
    #     )

    def terminate_job(self, production_job_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.terminate_job() is deprecated. "
            "Please use anyscale.job.terminate() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    def fetch_job_logs(self, job_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.fetch_job_logs() is deprecated. "
            "Please use anyscale.job.get_logs() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    def fetch_production_job_logs(self, production_job_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.fetch_production_job_logs() is deprecated. "
            "Please use anyscale.job.get_logs() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    def get_job_logs_download(self, job_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_job_logs_download() is deprecated. "
            "Please use anyscale.job.get_logs() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    def get_job_logs_stream(self, job_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_job_logs_stream() is deprecated. "
            "Please use anyscale.job.get_logs() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    def search_jobs(self, jobs_query, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.search_jobs() is deprecated. "
            "Please use anyscale.job.list() instead."
            "See https://docs.anyscale.com/reference/job-api for more details."
        )

    # def list_production_jobs(self, **kwargs):
    #     raise AnyscaleSDKDeprecationError(
    #         "AnyscaleSDK.list_production_jobs() is deprecated. "
    #         "Please use anyscale.job.list() instead."
    #         "See https://docs.anyscale.com/reference/job-api for more details."
    #     )
    
    # Schedule
    def create_or_update_schedule(self, create_schedule, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.create_or_update_schedule() is deprecated. "
            "Please use anyscale.schedule.apply() instead. "
            "See https://docs.anyscale.com/reference/schedule-api for details."
        )

    def get_schedule(self, schedule_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.get_schedule() is deprecated. "
            "Please use anyscale.schedule.status() instead. "
            "See https://docs.anyscale.com/reference/schedule-api for details."
        )

    def list_schedules(self, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.list_schedules() is deprecated. "
            "Please use anyscale.schedule.list() instead. "
            "See https://docs.anyscale.com/reference/schedule-api for details."
        )

    def pause_schedule(self, schedule_id, pause_schedule, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.pause_schedule() is deprecated. "
            "Please use anyscale.schedule.set_state() instead. "
            "See https://docs.anyscale.com/reference/schedule-api for details."
        )

    def run_schedule(self, schedule_id, **kwargs):
        raise AnyscaleSDKDeprecationError(
            "AnyscaleSDK.run_schedule() is deprecated. "
            "Please use anyscale.schedule.trigger() instead. "
            "See https://docs.anyscale.com/reference/schedule-api for details."
        )
