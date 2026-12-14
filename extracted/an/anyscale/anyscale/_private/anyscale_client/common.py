from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Dict, Generator, List, Optional, Tuple

from anyscale._private.models.image_uri import ImageURI
from anyscale.client.openapi_client.models import (
    AdminCreatedUser,
    AdminCreateUser,
    AnyscaleServiceAccount,
    ApplyPolicyResult,
    ApplyProductionServiceMultiVersionV2Model,
    Cloud,
    ClusterDashboardNode,
    ClusterdashboardnodeListResponse,
    ClusteroperationResponse,
    CollaboratorType,
    ComputeTemplateConfig,
    CreateCloudCollaborator,
    CreateExperimentalWorkspace,
    CreateInternalProductionJob,
    CreateResourceQuota,
    CreateUserProjectCollaborator,
    DecoratedcloudListResponse,
    DecoratedCloudResource,
    DecoratedComputeTemplate,
    DecoratedjobqueueListResponse,
    DecoratedlistserviceapimodelListResponse,
    DecoratedproductionjobListResponse,
    DecoratedProductionServiceV2APIModel,
    DecoratedProductionServiceV2VersionAPIModel,
    DescribeSystemWorkloadResponse,
    FreePodShapePreview,
    GpuDetail,
    InternalProductionJob,
    JobQueueSortDirective,
    LogDownloadResult,
    LogFileChunk,
    LogItemBatch,
    NodeGpusResponse,
    OrganizationCollaborator,
    OrganizationcollaboratorListResponse,
    OrganizationInvitation,
    PolicyResponse,
    PrincipalLookupResult,
    PrincipalRoleBindings,
    Project,
    ProjectBase,
    ProjectListResponse,
    ResourcepolicyitemListResponse,
    ResourceQuota,
    ResourceTagResourceType,
    RoleBindingPolicy,
    RoleMetadata,
    ServerSessionToken,
    SessionState,
    SkillsManifestResponse,
    TermsStatusResponse,
    UnifiedeventListResponse,
    UpdatePolicyRequest,
    UpdateProject,
    UserGroup,
    UsergroupListResponse,
    WarmPool,
    WarmPoolHosts,
    WarmPoolSettings,
    WorkspaceDataplaneProxiedArtifacts,
    WriteProject,
)
from anyscale.client.openapi_client.models.apply_scheduler_config_request import (
    ApplySchedulerConfigRequest,
)
from anyscale.client.openapi_client.models.apply_scheduler_config_response import (
    ApplySchedulerConfigResponse,
)
from anyscale.client.openapi_client.models.consumer_response import ConsumerResponse
from anyscale.client.openapi_client.models.create_schedule import CreateSchedule
from anyscale.client.openapi_client.models.databricks_connection_config_item import (
    DatabricksConnectionConfigItem,
)
from anyscale.client.openapi_client.models.databricks_connection_info import (
    DatabricksConnectionInfo,
)
from anyscale.client.openapi_client.models.decorated_application_template import (
    DecoratedApplicationTemplate,
)
from anyscale.client.openapi_client.models.decorated_job_queue import DecoratedJobQueue
from anyscale.client.openapi_client.models.decorated_schedule import DecoratedSchedule
from anyscale.client.openapi_client.models.decorated_session import DecoratedSession
from anyscale.client.openapi_client.models.decoratedapplicationtemplate_list_response import (
    DecoratedapplicationtemplateListResponse,
)
from anyscale.client.openapi_client.models.decoratedschedule_list_response import (
    DecoratedscheduleListResponse,
)
from anyscale.client.openapi_client.models.job_run_summary import (
    JobRunSummary as APIJobRun,
)
from anyscale.client.openapi_client.models.overview_response import OverviewResponse
from anyscale.client.openapi_client.models.production_job import ProductionJob
from anyscale.client.openapi_client.models.queuerowresponse_list_response import (
    QueuerowresponseListResponse,
)
from anyscale.client.openapi_client.models.resource_tag_record import ResourceTagRecord
from anyscale.client.openapi_client.models.rollback_scheduler_config_request import (
    RollbackSchedulerConfigRequest,
)
from anyscale.client.openapi_client.models.scheduler_config_response import (
    SchedulerConfigResponse,
)
from anyscale.client.openapi_client.models.schedulerconfigversionsummary_list_response import (
    SchedulerconfigversionsummaryListResponse,
)
from anyscale.client.openapi_client.models.session_ssh_key import SessionSshKey
from anyscale.client.openapi_client.models.workloadresponse_list_response import (
    WorkloadresponseListResponse,
)
from anyscale.client.openapi_client.models.workspace_ssh_details import (
    WorkspaceSshDetails,
)
from anyscale.sdk.anyscale_client.models import (
    ApplyProductionServiceV2Model,
    Cluster,
    ClusterCompute,
    ClusterEnvironment,
    ProductionServiceV2VersionModel,
    TrafficPolicy,
)
from anyscale.sdk.anyscale_client.models.cluster_environment_build import (
    ClusterEnvironmentBuild,
)
from anyscale.utils.workspace_notification import WorkspaceNotification


# TODO(edoakes): figure out a sane policy for this.
# Maybe just make it part of the release process to update it, or fetch the
# default builds and get the latest one. The best thing to do is probably
# to populate this in the backend.
DEFAULT_RAY_VERSION = "2.60.1"  # RAY_RELEASE_UPDATE: update to latest version
DEFAULT_PYTHON_VERSION = "py311"
RUNTIME_ENV_PACKAGE_FORMAT = "pkg_{content_hash}.zip"

# All workspace cluster names should start with this prefix.
WORKSPACE_CLUSTER_NAME_PREFIX = "workspace-cluster-"

DEFAULT_MAX_RUNS_PER_JOB = 100


class CloudNotFoundError(ValueError):
    """Raised when a cloud name cannot be resolved to a cloud ID."""


class AnyscaleClientInterface(ABC):
    @abstractmethod
    def get_job_ui_url(self, job_id: str) -> str:
        """Get a URL to the webpage for a job."""
        raise NotImplementedError

    @abstractmethod
    def get_service_ui_url(self, service_id: str) -> str:
        """Get a URL to the webpage for a service."""
        raise NotImplementedError

    @abstractmethod
    def get_compute_config_ui_url(self, compute_config_id: str, *, cloud_id: str) -> str:
        """Get a URL to the webpage for a compute config."""
        raise NotImplementedError

    @abstractmethod
    def get_current_workspace_id(self) -> Optional[str]:
        """Returns the ID of the workspace this is running in (or `None`)."""
        raise NotImplementedError

    @abstractmethod
    def inside_workspace(self) -> bool:
        """Returns true if this code is running inside a workspace."""
        raise NotImplementedError

    @abstractmethod
    def get_workspace_requirements_path(self) -> Optional[str]:
        """Returns the path to the workspace-managed requirements file.

        Returns None if dependency tracking is disable or the file does not exist or is not in a workspace.
        """
        raise NotImplementedError

    @abstractmethod
    def get_workspace_env_vars(self) -> Optional[Dict[str, str]]:
        """Returns the environment variables specified in workspace runtime dependencies."""
        raise NotImplementedError

    @abstractmethod
    def get_current_workspace_cluster(self) -> Optional[Cluster]:
        """Get the cluster model for the workspace this code is running in.

        Returns None if not running in a workspace.
        """
        raise NotImplementedError

    def send_workspace_notification(self, notification: WorkspaceNotification):
        """Send a workspace notification to be displayed to the user.

        This is a no-op if called from outside a workspace.
        """
        raise NotImplementedError

    @abstractmethod
    def get_project_id(
        self, *, parent_cloud_id: Optional[str] = None, name: Optional[str] = None
    ) -> str:
        """Get the project ID.

        If name is passed, projects with that name will be checked for a project with
        a cloud matching parent_cloud_id. If a match is found the cloud id is returned,
        otherwise a ValueError is raised.

        If name is not passed, but parent_cloud_id is, the default project for that cloud
        will be used.

        If running in a workspace, returns the workspace project ID.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cloud_id(
        self, *, cloud_name: Optional[str] = None, compute_config_id: Optional[str]
    ) -> str:
        """Get the cloud ID for the provided cloud name or compute config ID.

        If both arguments are None:
            - if running in a workspace, get the workspace's cloud ID.
            - else, get the user's default cloud ID.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cloud(self, *, cloud_id: str) -> Optional[Cloud]:
        """Get the cloud model for the provided cloud ID.

        Returns `None` if the cloud ID was not found.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cloud_by_name(self, *, name: str) -> Optional[Cloud]:
        """Get the cloud model for the provided cloud name.

        Returns `None` if the cloud name was not found.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cloud_resource_by_name(
        self, cloud_id: str, cloud_resource_name: str
    ) -> Optional[DecoratedCloudResource]:
        """Get a cloud resource by name."""
        raise NotImplementedError

    @abstractmethod
    def get_default_cloud(self) -> Optional[Cloud]:
        """Get the user's default cloud."""
        raise NotImplementedError

    @abstractmethod
    def list_clouds(
        self, *, paging_token: Optional[str] = None, count: Optional[int] = None
    ) -> DecoratedcloudListResponse:
        """List clouds with optional paging.

        Returns a paged response with `.results` and `.metadata.next_paging_token`.
        """
        raise NotImplementedError

    @abstractmethod
    def add_cloud_collaborators(
        self, cloud_id: str, collaborators: List[CreateCloudCollaborator]
    ) -> None:
        """Batch add collaborators to a cloud."""
        raise NotImplementedError

    @abstractmethod
    def list_cloud_resources(self, cloud_id: str) -> List[DecoratedCloudResource]:
        """List the cloud resources of the provided cloud ID."""
        raise NotImplementedError

    @abstractmethod
    def terminate_system_cluster(
        self,
        cloud_id: str,
        cloud_resource_id: Optional[str] = None,
        *,
        skip_if_nothing_to_terminate: bool = False,
    ) -> Optional[ClusteroperationResponse]:
        """Terminate the system cluster for the provided cloud ID.

        Terminates the system cluster of the given cloud resource, or of the cloud's
        primary cloud resource if none is given. With skip_if_nothing_to_terminate,
        returns None instead of raising when that cloud resource has no system cluster
        or it is already terminated.
        """
        raise NotImplementedError

    @abstractmethod
    def describe_system_workload_get_status(
        self, cloud_id: str, cloud_resource_id: Optional[str] = None
    ) -> str:
        """Get the status of the system cluster for the provided cloud ID.

        Describes the system cluster of the given cloud resource, or of the cloud's
        primary cloud resource if none is given.
        """
        raise NotImplementedError

    @abstractmethod
    def create_compute_config(
        self, config: ComputeTemplateConfig, *, name: Optional[str] = None
    ) -> Tuple[str, str]:
        """Create a compute config and return its ID.

        If a name is not provided, the compute config will be "anonymous."

        Returns (name, ID).
        """
        raise NotImplementedError

    @abstractmethod
    def create_compute_config_with_previews(
        self, config: ComputeTemplateConfig, *, name: Optional[str] = None
    ) -> Tuple[str, str, List[FreePodShapePreview]]:
        """Create a compute config as create_compute_config does.

        Returns (name, ID, previews). The previews are the instance types each free pod shape
        group matched when the config was saved, one per group and cloud resource, and empty when
        the response holds none.
        """
        raise NotImplementedError

    @abstractmethod
    def get_compute_config_id(
        self,
        compute_config_name: Optional[str] = None,
        cloud: Optional[str] = None,
        *,
        cloud_id: Optional[str] = None,
        include_archived=False,
    ) -> Optional[str]:
        """Get the compute config ID for the provided name.

        A lookup by name is limited to one cloud by `cloud` (a name) or `cloud_id`;
        pass at most one. With neither, it searches every cloud the caller can read.

        If compute_config_name is None:
            - if running in a workspace, get the workspace's compute config ID.
            - else, get the user's default compute config ID.

        Returns None if the compute config name does not exist.
        """
        raise NotImplementedError

    @abstractmethod
    def get_compute_config(self, compute_config_id: str) -> Optional[DecoratedComputeTemplate]:
        """Get the compute config for the provided ID.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def archive_compute_config(self, *, compute_config_id: str):
        """Archive the compute config for the provided ID."""
        raise NotImplementedError

    @abstractmethod
    def unarchive_compute_config(self, *, compute_config_id: str):
        """Unarchive the compute config for the provided ID."""
        raise NotImplementedError

    @abstractmethod
    def search_cluster_computes(self, query: Dict[str, Any]):
        """Search for cluster computes matching the provided query.

        Args:
            query: Dictionary containing search parameters including:
                - paging: Pagination parameters (count, paging_token)
                - name: Name filter
                - cloud_id: Cloud ID filter
                - creator_id: Creator ID filter
                - sort_by_clauses: Sorting parameters

        Returns:
            Search result with results list and metadata
        """
        raise NotImplementedError

    @abstractmethod
    def get_default_compute_config(
        self, *, cloud_id: str, cloud_resource_id: Optional[str] = None
    ) -> ClusterCompute:
        """Get the default compute config for the provided cloud ID."""
        raise NotImplementedError

    @abstractmethod
    def get_default_build_id(self) -> str:
        """Get the default build id.

        If running in a workspace, it returns the workspace build id.
        Else it returns the default build id.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cluster_env_by_name(
        self, name: str, cloud_id: Optional[str] = None
    ) -> Optional[ClusterEnvironment]:
        """Get a cluster environment by its name."""
        raise NotImplementedError

    @abstractmethod
    def list_cluster_env_builds(
        self, cluster_env_id: str
    ) -> Generator[ClusterEnvironmentBuild, None, None]:
        """List cluster environment builds for the provided cluster environment id.

        Returns a list of cluster environment builds.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cluster_env_build(self, build_id: str) -> Optional[ClusterEnvironmentBuild]:
        """Get the cluster env build."""
        raise NotImplementedError

    @abstractmethod
    def get_application_template(
        self, application_template_id: str
    ) -> Optional[DecoratedApplicationTemplate]:
        """Get an application template (image) by id."""
        raise NotImplementedError

    @abstractmethod
    def list_application_templates(  # noqa: PLR0913
        self,
        *,
        name: Optional[str],
        image_name: Optional[str],
        creator_id: Optional[str],
        project: Optional[str],
        include_archived: bool,
        defaults_first: bool,
        count: Optional[int],
        paging_token: Optional[str],
        cloud_id: Optional[str] = None,
    ) -> DecoratedapplicationtemplateListResponse:
        """List application templates accessible to the current user."""
        raise NotImplementedError

    @abstractmethod
    def get_cluster_env_build_id_from_containerfile(
        self,
        cluster_env_name: str,
        containerfile: str,
        anonymous: bool,
        ray_version: Optional[str] = None,
        containerfile_path: Optional[str] = None,
        cloud_id: Optional[str] = None,
    ) -> str:
        """Get the cluster environment build ID for the cluster environment with provided containerfile.
        Look for an existing cluster environment with the provided name.
        If found, reuse it. Else, create a new cluster environment. The created cluster environment will be anonymous if anonymous is True.
        Create a new cluster environment build with the provided containerfile or try to reuse one with the same containerfile if exists.
        """
        raise NotImplementedError

    @abstractmethod
    def get_deployment_infra_provider(self) -> str:
        """Get the deployment infrastructure provider (e.g. 'aws' or 'azure')."""
        raise NotImplementedError

    @abstractmethod
    def get_cluster_env_build_id_from_image_uri(
        self,
        image_uri: ImageURI,
        registry_login_secret: Optional[str] = None,
        ray_version: Optional[str] = None,
        name: Optional[str] = None,
        cloud_id: Optional[str] = None,
    ):
        """Get the cluster environment build ID for the cluster environment with provided image_uri.

        It maps a image_uri to a cluster env name if a name is not provided, and then use the name to get the cluster env.
        If there exists a cluster environment for the image_uri, it will reuse the cluster env.
        Else it will create a new cluster environment.
        It will create a new cluster environment build with the provided image_uri or try to reuse one with the same image_uri if exists.

        The same URI should map to the same cluster env name and therefore the build but it is not guaranteed since
        the name format can change.

        """
        raise NotImplementedError

    @abstractmethod
    def get_cluster_env_build_image_uri(
        self, cluster_env_build_id: str, use_image_alias: bool = False
    ) -> Optional[ImageURI]:
        """Get the image URI for the provided build ID.
        If `use_image_alias` is True, the container image alias will be used if the build is BYOD.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def archive_image(self, *, image_id: str) -> None:
        """Archive an image (cluster environment) by ID.

        Once archived, the image name will no longer be usable in the organization.
        """
        raise NotImplementedError

    @abstractmethod
    def unarchive_image(self, *, image_id: str) -> None:
        """Unarchive an image (cluster environment) by ID.

        Job queues that were sealed when the image was archived stay sealed.
        """
        raise NotImplementedError

    @abstractmethod
    def get_service(
        self,
        name: str,
        *,
        cloud: Optional[str],
        project: Optional[str],
        include_archived=False,
    ) -> Optional[DecoratedProductionServiceV2APIModel]:
        """Get a service by name. Filter by cloud and project.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def get_service_by_id(self, service_id: str) -> Optional[DecoratedProductionServiceV2APIModel]:
        """Get a service by id."""
        raise NotImplementedError

    @abstractmethod
    def list_services(  # noqa: PLR0913
        self,
        *,
        name: Optional[str],
        state_filter: Optional[List[str]],
        tag_filter: Optional[List[str]],
        creator_id: Optional[str],
        cloud: Optional[str],
        project: Optional[str],
        include_archived: bool,
        count: Optional[int],
        paging_token: Optional[str],
        sort_field: Optional[str],
        sort_order: Optional[str],
    ) -> DecoratedlistserviceapimodelListResponse:
        """List services."""
        raise NotImplementedError

    @abstractmethod
    def get_project(self, project_id: str) -> Project:
        """Get a project by id.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def list_projects(
        self,
        *,
        name_contains: Optional[str] = None,
        creator_id: Optional[str] = None,
        parent_cloud_id: Optional[str] = None,
        include_defaults: bool = True,
        sort_field: Optional[str] = None,
        sort_order: Optional[str] = None,
        paging_token: Optional[str] = None,
        count: Optional[int] = None,
    ) -> ProjectListResponse:
        """List projects."""
        raise NotImplementedError

    @abstractmethod
    def get_service_versions(
        self, service_id: str, read_all_versions: bool = False
    ) -> List[DecoratedProductionServiceV2VersionAPIModel]:
        """Get the versions of a service."""
        raise NotImplementedError

    @abstractmethod
    def create_project(self, project: WriteProject) -> ProjectBase:
        """Create a project."""
        raise NotImplementedError

    @abstractmethod
    def delete_project(self, project_id: str) -> None:
        """Delete a project."""
        raise NotImplementedError

    @abstractmethod
    def update_project(self, project_id: str, update_project: UpdateProject) -> Project:
        """Update a project and return the updated project."""
        raise NotImplementedError

    @abstractmethod
    def get_default_project(self, parent_cloud_id: str) -> Project:
        """Get the default project for the provided cloud ID."""
        raise NotImplementedError

    @abstractmethod
    def add_project_collaborators(
        self, project_id: str, collaborators: List[CreateUserProjectCollaborator]
    ) -> None:
        """Batch add collaborators to a project."""
        raise NotImplementedError

    @abstractmethod
    def get_job(
        self,
        *,
        name: Optional[str],
        job_id: Optional[str],
        cloud: Optional[str],
        project: Optional[str],
        include_archived: bool = False,
    ) -> Optional[ProductionJob]:
        """Get a job by either name or id. Filter by cloud and project.

        Args:
            name: Name of the job (alternative to job_id).
            job_id: Unique ID of the job. When provided, bypasses archive filtering.
            cloud: Cloud filter (only used with name).
            project: Project filter (only used with name).
            include_archived: Include archived jobs when searching by name.
                Ignored when using job_id.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def get_job_queue(self, job_queue_id: str) -> Optional[DecoratedJobQueue]:
        """Get a job queue by id.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def update_job_queue(
        self,
        job_queue_id: str,
        max_concurrency: Optional[int] = None,
        idle_timeout_s: Optional[int] = None,
    ) -> DecoratedJobQueue:
        """Update a job queue."""
        raise NotImplementedError

    @abstractmethod
    def get_job_runs(
        self,
        job_id: str,
        max_runs_per_job: Optional[int] = DEFAULT_MAX_RUNS_PER_JOB,
        run_name: Optional[str] = None,
    ) -> List[APIJobRun]:
        """Returns job runs for a given job id.

        max_runs_per_job limits the number of runs returned.
        If not provided, the server applies its default.
        run_name filters runs by exact name match.
        """
        raise NotImplementedError

    @abstractmethod
    def batch_get_job_runs(
        self,
        ha_job_ids: List[str],
        max_runs_per_job: Optional[int] = DEFAULT_MAX_RUNS_PER_JOB,
        run_name: Optional[str] = None,
    ) -> Dict[str, List[APIJobRun]]:
        """Returns job runs for multiple job ids, grouped by ha_job_id.

        Ordered by creation time descending. max_runs_per_job defaults to 10
        on the server if not provided.
        """
        raise NotImplementedError

    @abstractmethod
    def list_job_queues(  # noqa: PLR0913
        self,
        *,
        name: Optional[str] = None,
        creator_id: Optional[str] = None,
        cluster_status: Optional[SessionState] = None,
        project: Optional[str] = None,
        cloud: Optional[str] = None,
        tags_filter: Optional[Dict[str, List[str]]] = None,
        count: Optional[int] = None,
        paging_token: Optional[str] = None,
        sorting_directives: Optional[List[JobQueueSortDirective]] = None,
        include_archived: bool = False,
    ) -> DecoratedjobqueueListResponse:
        """List job queues.

        Args:
            include_archived: If True, include archived job queues in the results.
        """
        raise NotImplementedError

    @abstractmethod
    def delete_job_queue(self, job_queue_id: str) -> None:
        """Delete a job queue. Jobs previously submitted remain accessible."""
        raise NotImplementedError

    @abstractmethod
    def list_jobs(  # noqa: PLR0913
        self,
        *,
        name: Optional[str] = None,
        project_id: Optional[str] = None,
        cloud_id: Optional[str] = None,
        creator_id: Optional[str] = None,
        state_filter: Optional[List[str]] = None,
        archive_status: Optional[str] = None,
        tags_filter: Optional[List[str]] = None,
        count: Optional[int] = None,
        paging_token: Optional[str] = None,
        sort_field: Optional[str] = None,
        sort_order: Optional[str] = None,
        created_at_from: Optional[str] = None,
        created_at_to: Optional[str] = None,
        updated_at_from: Optional[str] = None,
        updated_at_to: Optional[str] = None,
        status_updated_at_from: Optional[str] = None,
        status_updated_at_to: Optional[str] = None,
    ) -> DecoratedproductionjobListResponse:
        """List jobs with filtering and pagination."""
        raise NotImplementedError

    @abstractmethod
    def rollout_service(
        self, model: ApplyProductionServiceV2Model
    ) -> DecoratedProductionServiceV2APIModel:
        """Deploy or update the service to use the provided config.

        Returns the service ID.
        """
        raise NotImplementedError

    @abstractmethod
    def rollout_service_multi_version(
        self, model: ApplyProductionServiceMultiVersionV2Model
    ) -> DecoratedProductionServiceV2APIModel:
        """Deploy or update the service to use the provided multi-version configs.

        Returns the service ID.
        """
        raise NotImplementedError

    @abstractmethod
    def rollback_service(self, service_id: str, *, max_surge_percent: Optional[int] = None):
        """Roll the service back to the primary version.

        This can only be used during an active rollout.
        """
        raise NotImplementedError

    @abstractmethod
    def update_service_traffic_policy(
        self,
        service_id: str,
        traffic_policy: TrafficPolicy,
        version_names: Optional[List[str]] = None,
    ):
        """Set the traffic policy of the named versions of the service, or of
        every version when `version_names` is None.

        This also applies during a rollout.
        """
        raise NotImplementedError

    @abstractmethod
    def terminate_service(self, service_id: str) -> DecoratedProductionServiceV2APIModel:
        """Mark the service to be terminated asynchronously."""
        raise NotImplementedError

    @abstractmethod
    def archive_service(self, service_id: str) -> DecoratedProductionServiceV2APIModel:
        """Mark the service to be archived asynchronously."""
        raise NotImplementedError

    @abstractmethod
    def delete_service(self, service_id: str) -> None:
        """Mark the service to be deleted asynchronously."""
        raise NotImplementedError

    @abstractmethod
    def add_service_secondary_auth_token(
        self, service_id: str
    ) -> DecoratedProductionServiceV2APIModel:
        """Generate a secondary bearer token for token rotation."""
        raise NotImplementedError

    @abstractmethod
    def delete_service_auth_token(
        self, service_id: str, auth_token: Optional[str] = None
    ) -> DecoratedProductionServiceV2APIModel:
        """Delete the specified bearer token for token rotation."""
        raise NotImplementedError

    @abstractmethod
    def submit_job(self, model: CreateInternalProductionJob) -> InternalProductionJob:
        """Submit the job to run."""
        raise NotImplementedError

    @abstractmethod
    def terminate_job(self, job_id: str):
        """Mark the job to be terminated asynchronously."""
        raise NotImplementedError

    @abstractmethod
    def archive_job(self, job_id: str):
        """Mark the job to be archived asynchronously."""
        raise NotImplementedError

    @abstractmethod
    def delete_job(self, job_id: str) -> None:
        """Delete a job and all associated job runs."""
        raise NotImplementedError

    @abstractmethod
    def upload_local_dir_to_cloud_storage(
        self,
        local_dir: str,
        *,
        cloud_id: str,
        excludes: Optional[List[str]] = None,
        overwrite_existing_file: bool = False,
        cloud_resource_name: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> str:
        """Upload the provided directory to cloud storage and return a URI for it.

        `cloud_resource_name` is the name or id of the cloud resource whose bucket
        receives the upload, or None for the cloud's primary resource.

        `project_id` is the project the upload is for. The backend places the zip under
        that project's folder when the cloud's bucket is organized by project.

        The directory will be zipped and the resulting URI can be used in a Ray runtime_env.

        The upload is preformed using a pre-signed URL fetched from Anyscale, so no
        local cloud provider authentication is required.

        The URI is content-addressable (containing a hash of the directory contents), so by
        default if the target file URI already exists it will not be overwritten.
        """
        raise NotImplementedError

    @abstractmethod
    def upload_local_dir_to_cloud_storage_multi_cloud_resource(
        self,
        local_dir: str,
        *,
        cloud_id: str,
        cloud_resource_names: List[Optional[str]],
        excludes: Optional[List[str]] = None,
        overwrite_existing_file: bool = False,
        project_id: Optional[str] = None,
    ) -> str:
        """Upload the provided directory to the object storage for each of the provided
        cloud resources and return the bucket path of the uploaded file.

        `project_id` is passed on as in `upload_local_dir_to_cloud_storage`.

        Each entry of `cloud_resource_names` is a cloud resource's name or id, or
        None for the cloud's primary resource.

        The directory will be zipped and the resulting bucket path will later be converted
        to a URI that can be used in a Ray runtime_env.

        The upload is preformed using a pre-signed URL fetched from Anyscale, so no
        local cloud provider authentication is required.

        The path is content-addressable (containing a hash of the directory contents), so by
        default if the target file path already exists it will not be overwritten.
        """
        raise NotImplementedError

    @abstractmethod
    def logs_for_job_run(
        self,
        job_run_id: str,
        head: bool = False,
        tail: bool = True,
        max_lines: Optional[int] = None,
        parse_json: Optional[bool] = None,
    ) -> str:
        """Returns the logs associated with a particular job run.

        The job_run_id is the backend id for the job run.

        Args:
        - parse_json: If true, we will always attempt to parse the logs as JSON.
            If false, we will always attempt to parse the logs as text. If None, we
            will attempt to parse the logs as JSON and fall back to text if parsing
            fails.
        """
        raise NotImplementedError

    @abstractmethod
    def controller_logs_for_service_version(
        self,
        service_version: ProductionServiceV2VersionModel,
        head: bool = False,
        max_lines: Optional[int] = None,
        parse_json: Optional[bool] = None,
    ) -> str:
        """
        Returns the controller logs associated with a particular service version.

        Args:
        - parse_json: If true, we will always attempt to parse the logs as JSON.
            If false, we will always attempt to parse the logs as text. If None, we
            will attempt to parse the logs as JSON and fall back to text if parsing
            fails.
        """
        raise NotImplementedError

    @abstractmethod
    def apply_schedule(self, model: CreateSchedule) -> DecoratedSchedule:
        """Creates or applies the schedule.

        Returns the DecoratedSchedule created.
        """
        raise NotImplementedError

    def get_schedule(
        self,
        *,
        name: Optional[str],
        id: Optional[str],  # noqa: A002
        cloud: Optional[str],
        project: Optional[str],
    ) -> Optional[DecoratedSchedule]:
        """Get a schedule by either name or id. Filter by cloud and project.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def set_schedule_state(self, id: str, is_paused: bool):  # noqa: A002
        """Set the state of a schedule with id."""
        raise NotImplementedError

    @abstractmethod
    def trigger_schedule(self, id: str):  # noqa: A002
        """Trigger a schedule with id."""
        raise NotImplementedError

    @abstractmethod
    def delete_schedule(self, schedule_id: str) -> None:
        """Delete a schedule."""
        raise NotImplementedError

    @abstractmethod
    def create_workspace(self, model: CreateExperimentalWorkspace) -> str:
        """Creates a workspace

        Returns the id of the workspace created.
        """
        raise NotImplementedError

    @abstractmethod
    def get_workspace(
        self,
        *,
        name: Optional[str],
        id: Optional[str],  # noqa: A002
        cloud: Optional[str],
        project: Optional[str],
    ) -> Optional[DecoratedSchedule]:
        """Get a workspace by either name or id. Filter by cloud and project.

        Returns None if not found.
        """
        raise NotImplementedError

    @abstractmethod
    def start_workspace(self, workspace_id: str):
        """Start a workspace."""
        raise NotImplementedError

    @abstractmethod
    def terminate_workspace(self, workspace_id: str):
        """Terminate a workspace."""
        raise NotImplementedError

    @abstractmethod
    def delete_workspace(self, workspace_id: str) -> None:
        """Delete a workspace."""
        raise NotImplementedError

    @abstractmethod
    def update_workspace_dependencies_offline_only(
        self, workspace_id: Optional[str], requirements: List[str]
    ):
        """Updates the dynamic dependencies of a workspace while the workspace is offline"""
        raise NotImplementedError

    @abstractmethod
    def update_workspace_env_vars_offline_only(
        self, workspace_id: Optional[str], env_vars: Dict[str, str]
    ):
        """Updates the dynamic dependencies of a workspace"""
        raise NotImplementedError

    @abstractmethod
    def get_workspace_cluster(self, workspace_id: Optional[str]) -> Optional[DecoratedSession]:
        """Get the cluster model for the provided workspace ID."""
        raise NotImplementedError

    @abstractmethod
    def get_workspace_proxied_dataplane_artifacts(
        self, workspace_id: str
    ) -> WorkspaceDataplaneProxiedArtifacts:
        """Get the dataplane artifacts of the workspace."""
        raise NotImplementedError

    @abstractmethod
    def get_cluster_head_node_ip(self, cluster_id: str) -> Optional[str]:
        """Get the head node IP of the cluster."""
        raise NotImplementedError

    @abstractmethod
    def get_cluster_ssh_key(self, cluster_id: str) -> SessionSshKey:
        """Get the SSH key for the cluster."""
        raise NotImplementedError

    @abstractmethod
    def get_kuberay_workspace_ssh_details(self, workspace_id: str) -> WorkspaceSshDetails:
        """Get host, key and token for a KubeRay workspace in one call."""
        raise NotImplementedError

    @abstractmethod
    def get_workspace_default_dir_name(self, workspace_id) -> str:
        """Get the default directory name for a workspace."""
        raise NotImplementedError

    @abstractmethod
    def update_workspace(
        self,
        *,
        workspace_id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        compute_config_id: Optional[str] = None,
        cluster_environment_build_id: Optional[str] = None,
        idle_timeout_minutes: Optional[int] = None,
        priority: Optional[int] = None,
    ):
        """Update a workspace."""
        raise NotImplementedError

    @abstractmethod
    def download_aggregated_instance_usage_csv(
        self,
        start_date: date,
        end_date: date,
        cloud_id: Optional[str] = None,
        project_id: Optional[str] = None,
        directory: Optional[str] = None,
        hide_progress_bar: bool = False,
    ) -> str:
        """Download the aggregated instance usage csv."""
        raise NotImplementedError

    @abstractmethod
    def get_metric_names(
        self,
        *,
        resource: Dict[str, str],
        start: Optional[float] = None,
        end: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Metric names with series for one resource.

        `resource` holds exactly one of cluster_id / workspace_id / ha_job_id /
        service_id. `start` / `end` are Unix seconds. Returns the Prometheus
        label-values body: {"status": "success", "data": [names...]}.
        """
        raise NotImplementedError

    @abstractmethod
    def query_metrics(
        self,
        *,
        promql_query: str,
        resource: Dict[str, str],
        time: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Instant PromQL query, restricted by the backend to `resource`.

        Returns the Prometheus body: {"status": ..., "data": {"resultType": ..., "result": ...}}.
        """
        raise NotImplementedError

    @abstractmethod
    def query_metrics_range(
        self,
        *,
        promql_query: str,
        resource: Dict[str, str],
        start: float,
        end: float,
        step: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Range PromQL query over [start, end] Unix seconds at `step` (e.g. "15s")."""
        raise NotImplementedError

    @abstractmethod
    def query_logs(  # noqa: PLR0913
        self,
        *,
        logql_query: str,
        resource: Dict[str, str],
        start_ns: int,
        end_ns: int,
        source_type: str,
        limit: int,
        reverse_sort: bool,
    ) -> LogItemBatch:
        """LogQL log query over one resource's logs within [start_ns, end_ns].

        `resource` holds exactly one of cluster_id / workspace_id / ha_job_id /
        service_id; the backend pins the query's stream selector to it. `source_type`
        is "application" or "system". Returns the batch: at most `limit` lines plus
        `last_timestamp`, the newest line's time in nanoseconds.
        """
        raise NotImplementedError

    @abstractmethod
    def get_node_gpus(
        self,
        *,
        cluster_id: str,
        node_id: str,
        time: Optional[float] = None,
    ) -> NodeGpusResponse:
        """DCGM telemetry of every GPU on a node, as of `time` (Unix seconds; now when None).

        The backend looks back over the cluster's lifetime (capped), so a terminated or
        dead node still answers, with its GPUs marked offline.
        """
        raise NotImplementedError

    @abstractmethod
    def get_gpu(
        self,
        *,
        cluster_id: str,
        gpu_uuid: str,
        time: Optional[float] = None,
    ) -> GpuDetail:
        """One GPU of a cluster by UUID, as of `time` (Unix seconds; now when None).

        Raises on a UUID the cluster never reported in the look-back window.
        """
        raise NotImplementedError

    @abstractmethod
    def list_log_files(  # noqa: PLR0913
        self,
        *,
        entity_type: str,
        entity_id: str,
        log_type: str,
        latest: bool,
        page_size: int,
        next_page_token: Optional[str] = None,
        job_run: Optional[str] = None,
        service_version: Optional[str] = None,
        ray_session: Optional[str] = None,
        node_type: Optional[str] = None,
        node_ip: Optional[str] = None,
        instance_id: Optional[str] = None,
        glob: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> LogDownloadResult:
        """One page of the log files a workload wrote to its cloud bucket, with a presigned
        URL per chunk (`GET /api/v2/logs/{entity_type}/{entity_id}/files`).

        `entity_type` is the backend's name (production_job, service, workspace, session)
        and `node_type` its NodeType value (head-node, worker-nodes).
        """
        raise NotImplementedError

    @abstractmethod
    def get_cluster_cloud_id(self, cluster_id: str) -> str:
        """The cloud a cluster runs in. Raises on an unknown cluster."""
        raise NotImplementedError

    @abstractmethod
    def describe_ray_observability_api(
        self, *, cloud_id: str, cluster_id: str, start_cluster: bool
    ) -> DescribeSystemWorkloadResponse:
        """Where the cloud's Ray task and actor data (observability_api) is served from.

        Describes the system cluster of the cloud resource `cluster_id` last ran in, and
        with `start_cluster` starts it when it is not running. `workload_service_url` and
        `workload_service_url_auth` are set only once the cluster serves the API; `status`
        says how far along it is, `is_enabled` whether the cloud has it at all. Raises
        ValueError when the backend refuses to start the cluster.
        """
        raise NotImplementedError

    @abstractmethod
    def get_observability_api_json(
        self, *, service_url: str, auth_url: str, path: str, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """GET `path` on the observability_api at `service_url` and return its JSON.

        `auth_url` is the describe response's `workload_service_url_auth`: one GET on it
        exchanges its token for the cookie every data request needs, the way the console
        does. Raises ValueError with the server's text on a 4xx or 5xx.
        """
        raise NotImplementedError

    @abstractmethod
    def get_cluster_node(
        self,
        *,
        cluster_id: str,
        node_id: str,
        session_name: Optional[str] = None,
    ) -> ClusterDashboardNode:
        """One node of a cluster by Ray node id, from the cluster dashboard.

        `session_name` picks a Ray session; None means the newest recent session that
        has the node. Raises on an unknown node, or on a cluster that is not ready yet.
        """
        raise NotImplementedError

    @abstractmethod
    def download_log_chunks(
        self,
        chunks: List[LogFileChunk],
        *,
        bearer_token: Optional[str] = None,
        parallelism: int = 10,
    ) -> List[str]:
        """The decoded text of each chunk, in the order given, fetched from its presigned
        URL with `bearer_token` as a Bearer Authorization header when set (GCP)."""
        raise NotImplementedError

    @abstractmethod
    def list_cluster_nodes(  # noqa: PLR0913
        self,
        *,
        cluster_id: str,
        session_name: Optional[str] = None,
        text_filter: Optional[str] = None,
        states_filter: Optional[List[str]] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> ClusterdashboardnodeListResponse:
        """One page of a cluster's nodes from the cluster dashboard, plus the total.

        Only the filters that are set are sent. A cluster that is not ready yet answers
        with an empty list and a total of 0.
        """
        raise NotImplementedError

    @abstractmethod
    def get_job_cluster_id(self, job_id: str) -> Optional[str]:
        """ID of the cluster the job's latest run is on; None when it has none yet.

        Takes the ID of any job, including the jobs a service version runs on. Raises on
        an unknown job.
        """
        raise NotImplementedError

    @abstractmethod
    def get_unified_events(  # noqa: PLR0913
        self,
        *,
        entity_type: str,
        entity_id: str,
        origin: Optional[List[str]] = None,
        level: Optional[List[str]] = None,
        message: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        ascending_order: bool = False,
        include_verbose_events: bool = False,
        instance_id: Optional[str] = None,
        instance_node_ip: Optional[str] = None,
        autoscaler_resource_bundles: Optional[List[str]] = None,
        count: Optional[int] = None,
        paging_token: Optional[str] = None,
    ) -> UnifiedeventListResponse:
        """Fetch one page of events for a job, service, workspace or cluster (session).

        `origin=None` means "all origins". An empty list must never be sent: the backend
        reads it as "match nothing".
        """
        raise NotImplementedError

    @abstractmethod
    def create_api_key(self, duration: float, user_id: Optional[str]) -> ServerSessionToken:
        """Create a new API key."""
        raise NotImplementedError

    @abstractmethod
    def rotate_api_key(self, user_id: str) -> None:
        """Rotate the API key for user."""
        raise NotImplementedError

    @abstractmethod
    def admin_batch_create_users(
        self, admin_create_users: List[AdminCreateUser]
    ) -> List[AdminCreatedUser]:
        """Batch create, as an admin, users without email verification."""
        raise NotImplementedError

    @abstractmethod
    def create_organization_invitations(self, emails: List[str]) -> Tuple[List[str], List[str]]:
        """Create organization invitations."""
        raise NotImplementedError

    @abstractmethod
    def list_organization_invitations(self) -> List[OrganizationInvitation]:
        """List organization invitations."""
        raise NotImplementedError

    @abstractmethod
    def delete_organization_invitation(self, email: str) -> OrganizationInvitation:
        """Delete organization invitation."""
        raise NotImplementedError

    @abstractmethod
    def get_organization_collaborators(
        self,
        email: Optional[str] = None,
        name: Optional[str] = None,
        collaborator_type: Optional[CollaboratorType] = None,
        is_service_account: Optional[bool] = None,
    ) -> List[OrganizationCollaborator]:
        raise NotImplementedError

    @abstractmethod
    def list_organization_collaborators(
        self,
        *,
        email: Optional[str] = None,
        name: Optional[str] = None,
        collaborator_type: Optional[CollaboratorType] = None,
        is_service_account: Optional[bool] = None,
        count: Optional[int] = None,
        paging_token: Optional[str] = None,
    ) -> OrganizationcollaboratorListResponse:
        """List organization collaborators with pagination support."""
        raise NotImplementedError

    @abstractmethod
    def delete_organization_collaborator(self, identity_id: str) -> None:
        """Delete organization collaborator."""
        raise NotImplementedError

    @abstractmethod
    def create_service_account(self, name: str) -> AnyscaleServiceAccount:
        """Create a service account."""
        raise NotImplementedError

    @abstractmethod
    def create_resource_quota(self, create_resource_quota: CreateResourceQuota) -> ResourceQuota:
        """Create a resource quota."""
        raise NotImplementedError

    @abstractmethod
    def list_resource_quotas(
        self,
        name: Optional[str] = None,
        cloud_id: Optional[str] = None,
        creator_id: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        max_items: int = 20,
    ) -> List[ResourceQuota]:
        """List resource quotas."""
        raise NotImplementedError

    @abstractmethod
    def delete_resource_quota(self, resource_quota_id: str) -> None:
        """Delete a resource quota."""
        raise NotImplementedError

    @abstractmethod
    def set_resource_quota_status(self, resource_quota_id: str, is_enabled: bool) -> None:
        """Set the status of a resource quota."""
        raise NotImplementedError

    @abstractmethod
    def apply_warm_pool(self, cloud_id: str, name: str, settings: WarmPoolSettings) -> WarmPool:
        """Create the cloud's warm pool of that name, or change the limits of the one that exists."""
        raise NotImplementedError

    @abstractmethod
    def get_warm_pool(self, cloud_id: str, name: str) -> WarmPool:
        """Get one of the cloud's warm pools by name."""
        raise NotImplementedError

    @abstractmethod
    def list_warm_pools(self, cloud_id: str) -> List[WarmPool]:
        """List the cloud's warm pools, newest first."""
        raise NotImplementedError

    @abstractmethod
    def list_warm_pool_hosts(self, cloud_id: str, name: str) -> WarmPoolHosts:
        """List the hosts of one of the cloud's warm pools."""
        raise NotImplementedError

    @abstractmethod
    def delete_warm_pool(self, cloud_id: str, name: str) -> None:
        """Delete one of the cloud's warm pools by name."""
        raise NotImplementedError

    # ---- Scheduler config ----

    @abstractmethod
    def apply_scheduler_config(
        self,
        request: ApplySchedulerConfigRequest,
    ) -> ApplySchedulerConfigResponse:
        """Apply a new scheduler config version (creates a new active version)."""
        raise NotImplementedError

    @abstractmethod
    def rollback_scheduler_config(
        self,
        request: RollbackSchedulerConfigRequest,
    ) -> ApplySchedulerConfigResponse:
        """Apply an existing scheduler config version's contents as a new active version."""
        raise NotImplementedError

    @abstractmethod
    def get_active_scheduler_config(self) -> SchedulerConfigResponse:
        """Get the active scheduler config for the org."""
        raise NotImplementedError

    @abstractmethod
    def get_scheduler_config_version(
        self,
        version: int,
    ) -> SchedulerConfigResponse:
        """Get a specific scheduler config version."""
        raise NotImplementedError

    @abstractmethod
    def list_scheduler_config_versions(
        self,
        *,
        count: Optional[int] = None,
        paging_token: Optional[str] = None,
    ) -> SchedulerconfigversionsummaryListResponse:
        """Per-page wrapper. Returns a page response with .results and .metadata.next_paging_token."""
        raise NotImplementedError

    # ---- Scheduler queues (live state) ----

    @abstractmethod
    def list_scheduler_queues(
        self,
        *,
        limit: Optional[int] = None,
        paging_token: Optional[str] = None,
    ) -> QueuerowresponseListResponse:
        """One page of the org's active scheduler queues.

        Returns the page response, with .results and .metadata.next_paging_token.
        """
        raise NotImplementedError

    @abstractmethod
    def list_scheduler_queue_workloads(
        self,
        queue_id: str,
        *,
        state: str,
        limit: Optional[int] = None,
    ) -> WorkloadresponseListResponse:
        """The pending or running workloads of one scheduler queue.

        `state` is "pending" or "running". Returns the list response, with .results and
        .metadata.total (every workload in that state, not only the ones returned).
        """
        raise NotImplementedError

    @abstractmethod
    def get_scheduler_overview(self) -> OverviewResponse:
        """The org-wide scheduler rollup: totals, utilization, clouds and topology."""
        raise NotImplementedError

    @abstractmethod
    def list_scheduler_top_consumers(
        self,
        *,
        limit: Optional[int] = None,
        queue_id: Optional[str] = None,
    ) -> List[ConsumerResponse]:
        """The clusters holding the most nodes, org-wide or in one queue."""
        raise NotImplementedError

    @abstractmethod
    def upsert_resource_tags(
        self,
        resource_type: ResourceTagResourceType,
        resource_id: str,
        tags: Dict[str, str],
    ) -> None:
        """Upsert tags (add/update) for a resource."""
        raise NotImplementedError

    @abstractmethod
    def delete_resource_tags(
        self,
        resource_type: ResourceTagResourceType,
        resource_id: str,
        keys: List[str],
    ) -> None:
        """Delete tags for the provided keys from a resource."""
        raise NotImplementedError

    @abstractmethod
    def list_resource_tags(
        self, resource_type: ResourceTagResourceType, resource_id: str
    ) -> List[ResourceTagRecord]:
        """List tags for a resource as ResourceTagRecord entries."""
        raise NotImplementedError

    @abstractmethod
    def list_user_groups(
        self,
        *,
        count: int = 50,
        paging_token: Optional[str] = None,
    ) -> "UsergroupListResponse":
        """List user groups in the organization."""
        raise NotImplementedError

    @abstractmethod
    def get_user_group(self, group_id: str) -> "UserGroup":
        """Get a specific user group by ID."""
        raise NotImplementedError

    @abstractmethod
    def list_user_group_memberships(self) -> Dict:
        """List all user groups with their members.

        Returns:
            Dict containing groups with their members, including is_service_account flag.
        """
        raise NotImplementedError

    @abstractmethod
    def update_resource_policy(
        self,
        resource_type: str,
        resource_id: str,
        policy: "UpdatePolicyRequest",
    ) -> None:
        """Update user group permission policy for a resource."""
        raise NotImplementedError

    @abstractmethod
    def get_resource_policy(
        self,
        resource_type: str,
        resource_id: str,
    ) -> "PolicyResponse":
        """Get user group permission policy for a resource."""
        raise NotImplementedError

    @abstractmethod
    def list_resource_policies(
        self,
        resource_type: str,
    ) -> "ResourcepolicyitemListResponse":
        """List permission policies for all resources of a specific type."""
        raise NotImplementedError

    @abstractmethod
    def list_roles(
        self,
        *,
        name: Optional[str] = None,
        ids: Optional[List[str]] = None,
        include_archived: bool = False,
        max_items: Optional[int] = None,
    ) -> List["RoleMetadata"]:
        """Every role the caller's organization may assign, the platform's included.

        Naming ids also fills in each role's permissions, which a listing
        leaves out. max_items caps how many are read, None reads every page.
        """
        raise NotImplementedError

    @abstractmethod
    def generate_role_binding_policy(
        self,
        resource_type: str,
        resource_id: str,
    ) -> "RoleBindingPolicy":
        """The role bindings a resource holds, in the shape an apply accepts."""
        raise NotImplementedError

    @abstractmethod
    def apply_role_binding_policy(
        self,
        resource_type: str,
        resource_id: str,
        policy: "RoleBindingPolicy",
        dry_run: bool,
    ) -> "ApplyPolicyResult":
        """Make a resource hold the role bindings a policy states, and only those."""
        raise NotImplementedError

    @abstractmethod
    def list_assignable_roles(
        self,
        resource_type: str,
        resource_id: str,
        *,
        ids: List[str],
        include_archived: bool = False,
    ) -> List["RoleMetadata"]:
        """The roles with these ids, readable by anyone who manages IAM on the resource."""
        raise NotImplementedError

    @abstractmethod
    def list_resource_principals(
        self,
        resource_type: str,
        resource_id: str,
    ) -> List["PrincipalRoleBindings"]:
        """Every principal holding a role directly on the resource, with its name."""
        raise NotImplementedError

    @abstractmethod
    def lookup_resource_principal(
        self,
        resource_type: str,
        resource_id: str,
        principal_id: str,
    ) -> Optional["PrincipalLookupResult"]:
        """The principal with this id in the caller's organization, or None."""
        raise NotImplementedError

    @abstractmethod
    def list_schedules(
        self,
        *,
        name: Optional[str] = None,
        project_id: Optional[str] = None,
        cloud_id: Optional[str] = None,
        creator_id: Optional[str] = None,
        count: Optional[int] = None,
        paging_token: Optional[str] = None,
        sort_field: Optional[str] = None,
        sort_order: Optional[str] = None,
    ) -> DecoratedscheduleListResponse:
        """List schedules with filtering and pagination."""
        raise NotImplementedError

    @abstractmethod
    def migrate_scim_permissions(
        self,
        *,
        dry_run: bool = True,
        acknowledge_user_removal_count: Optional[int] = None,
    ) -> Dict:
        """Migrate organization permissions to SCIM-based user group permissions.

        This removes ALL direct user permissions so that users only have permissions
        through their user groups.

        Args:
            dry_run: If True (default), only simulate the migration without making changes.
                     Pass False to actually apply the changes.
            acknowledge_user_removal_count: The exact number of users the caller intends
                     to remove. Required when the run exceeds the server-side removal cap.
        """
        raise NotImplementedError

    @abstractmethod
    def list_scim_user_permissions(self, user_id: Optional[str] = None) -> Dict:
        """List users and their effective permissions (clouds/projects) plus org owners.

        Args:
            user_id: Optional user ID to filter. If provided, only that user's permissions
                     are returned.
        """
        raise NotImplementedError

    @abstractmethod
    def scim_migration_preview(self) -> Dict:
        """Preview permission changes from users' perspective before SCIM enforcement.

        This compares current effective permissions (direct + user group)
        with post-migration permissions (user group only) and returns only
        the actual changes users will experience.
        """
        raise NotImplementedError

    @abstractmethod
    def list_databricks_connections(
        self, *, name: Optional[str] = None
    ) -> List[DatabricksConnectionConfigItem]:
        """List Databricks connections."""
        raise NotImplementedError

    @abstractmethod
    def get_databricks_connection(self, connection_id: str) -> DatabricksConnectionInfo:
        """Get a Databricks connection by ID."""
        raise NotImplementedError

    @abstractmethod
    def get_user_info(self) -> Any:
        """Get information about the current user."""
        raise NotImplementedError

    # ---- Skills ----

    @abstractmethod
    def get_skills_manifest(
        self,
        *,
        version: Optional[str] = None,
        include_bundle_url: bool = True,
    ) -> SkillsManifestResponse:
        """Get the skills manifest for a version.

        When include_bundle_url is False, the response omits the presigned
        bundle URL and checksum, and the backend does not require the user
        to have accepted the license terms.
        """
        raise NotImplementedError

    @abstractmethod
    def get_skills_terms(self, *, version: Optional[str] = None) -> TermsStatusResponse:
        """Get the current user's terms acceptance status for a skills version."""
        raise NotImplementedError

    @abstractmethod
    def accept_skills_terms(self, *, license_hash: str) -> None:
        """Accept the skills license terms."""
        raise NotImplementedError
