"""A service for finding artifacts."""

from __future__ import annotations

import collections
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Deque, Dict, Optional, Union

import inject
import structlog
from evergreen import Task, Version
from requests.exceptions import HTTPError

from db_contrib_tool.config import DownloadTarget, SetupReproEnvConfig
from db_contrib_tool.services.evergreen_service import (
    EvergreenService,
    NON_VERSION_PROJECTS,
    MONGO_PROJECT_PREFIX,
    ANY_VERSION_PROJECT_RE,
    RELEASE_VERSION_PROJECT_RE
)
from db_contrib_tool.services.git_service import GitService
from db_contrib_tool.services.platform_service import PlatformService
from db_contrib_tool.setup_repro_env.request_models import (
    BRANCH_FALLBACK,
    EvgUrlsInfo,
    RequestTarget,
    RequestType,
)

LOGGER = structlog.get_logger(__name__)

# In Evergreen, we upload artifacts to mciuploads S3 bucket that moves files to deep archive after a year
# which makes artifacts unreachable via URLs provided by Evergreen
EVERGREEN_LOOKBACK_LIMIT_DAYS = 365


class MissingBuildVariantError(Exception):
    """An error representing missing build variants."""

    pass


class EvergreenVersionIsTooOld(Exception):
    """An error indicating that found evergreen version is too old."""

    pass


class TaskDependencyParser:
    """Parse dependencies for a given task."""

    @staticmethod
    def get_compile_dependency(task: Task, binary_task_name: str) -> Optional[str]:
        """Get the ID of the task to download the binaries."""
        if task.depends_on is not None:
            for dependency in task.depends_on:
                task_id = dependency["id"]
                if binary_task_name in task_id:
                    return task_id
        return None


class ArtifactDiscoveryService:
    """A service for finding artifacts."""

    @inject.autoparams()
    def __init__(
        self,
        evg_service: EvergreenService,
        platform_service: PlatformService,
        setup_repro_config: SetupReproEnvConfig,
        git_service: GitService,
    ) -> None:
        """
        Initialize the service.

        :param evg_service: Service for interacting with evergreen.
        :param platform_service: Service for discovering platform information.
        :param setup_repro_config: Configuration for setuping up a repro environment.
        :param git_service: Service for performing git workflows.
        """
        self.evg_service = evg_service
        self.platform_service = platform_service
        self.setup_repro_config = setup_repro_config
        self.git_service = git_service

    def find_artifacts(
        self,
        request: RequestTarget,
        requested_variant: Optional[str],
        target: DownloadTarget,
        ignore_failed_push: bool,
        fallback_to_master: bool,
        starting_commit: Optional[str] = None,
        prefer_staging: bool = False,
    ) -> Optional[EvgUrlsInfo]:
        """
        Find the artifacts generated for the given request.

        :param request: Request of mongo instance to find.
        :param requested_variant: Name of build variant that was requested.
        :param target: Attributes of the build variant to download from.
        :param ignore_failed_push: Whether a failed push should raise an exception.
        :param fallback_to_master: Fallback to the master branch if binaries were not found.
        :param starting_commit: When scanning multiple commits, start scanning after this commit.
        :param prefer_staging: Look in the '-staging' Evergreen projects instead of the regular ones.
        :return: Links to found artifacts.
        """
        staging_suffix = "-staging" if prefer_staging else ""
        if request.request_type == RequestType.EVG_VERSION:
            artifact_urls = self.find_artifact_urls_for_version(
                request.identifier, requested_variant, target, ignore_failed_push
            )

        elif request.request_type == RequestType.EVG_TASK:
            task = self.evg_service.get_task(request.identifier)

            # For tasks that depend on other tasks to generate artifacts, we go one step
            # further to ensure we get the correct variant that has the artifacts.
            compile_task_id = TaskDependencyParser.get_compile_dependency(
                task, self.setup_repro_config.get_default_binary_task()
            )

            if compile_task_id is not None:
                task = self.evg_service.get_task(compile_task_id)

            if requested_variant is None:
                requested_variant = task.build_variant

            artifact_urls = self.find_artifact_urls_for_version(
                task.version_id, requested_variant, target, ignore_failed_push
            )

        elif request.request_type == RequestType.GIT_BRANCH:
            mongo_project = f"{MONGO_PROJECT_PREFIX}{request.identifier}"
            try:
                artifact_urls = self.scan_for_artifact_urls(
                    mongo_project, requested_variant, target, ignore_failed_push, starting_commit
                )
            except MissingBuildVariantError:
                if mongo_project in NON_VERSION_PROJECTS:
                    other_project = find_fallback_project(mongo_project)
                    LOGGER.info(
                        "Could not find expected build variant trying other project",
                        mongo_project=mongo_project,
                        other_project=other_project,
                    )
                    artifact_urls = self.scan_for_artifact_urls(
                        other_project,
                        requested_variant,
                        target,
                        ignore_failed_push,
                        starting_commit,
                    )
                else:
                    raise

        elif request.request_type == RequestType.MONGO_RELEASE_VERSION:
            mongo_project = f"{MONGO_PROJECT_PREFIX}v{request.identifier}{staging_suffix}"
            try:
                artifact_urls = self.scan_for_artifact_urls(
                    mongo_project, requested_variant, target, ignore_failed_push
                )
            except HTTPError as err:
                if err.response.status_code == 404 and staging_suffix:
                    # No staging project exists for this series (e.g. an older series that
                    # never had one) -- fall back to the regular project rather than treating
                    # this as a missing version.
                    LOGGER.warning(
                        "Staging project not found; falling back to non-staging project",
                        staging_project=mongo_project,
                    )
                    return self.find_artifacts(
                        request,
                        requested_variant,
                        target,
                        ignore_failed_push,
                        fallback_to_master,
                        starting_commit,
                        prefer_staging=False,
                    )
                if err.response.status_code == 404 and fallback_to_master:
                    LOGGER.warning(
                        "Unable to find requested mongo version, falling back to default branch",
                        requested_version=request.identifier,
                        default_branch=BRANCH_FALLBACK,
                    )
                    return self.find_artifacts(
                        request.branch_fallback(),
                        requested_variant,
                        target,
                        ignore_failed_push,
                        False,
                    )
                raise

            if artifact_urls is None:
                # This may be a new branch that hasn't had any artifacts built yet, so for that
                # case, we will fallback to searching the master branch for usable artifacts.
                artifact_urls = self.handle_new_branch_fallback(
                    request.identifier, requested_variant, target, ignore_failed_push
                )

        elif request.request_type in (
            RequestType.MONGO_PATCH_VERSION,
            RequestType.MONGO_LAST_PATCH_VERSION,
        ):
            tag = f"r{request.identifier}"
            commit = self.git_service.get_commit_from_tag(tag)
            artifact_urls = self.find_artifact_urls_for_commit(
                commit, requested_variant, target, ignore_failed_push
            )

        elif request.request_type == RequestType.GIT_COMMIT:
            artifact_urls = self.find_artifact_urls_for_commit(
                request.identifier, requested_variant, target, ignore_failed_push
            )

        else:
            raise ValueError(f"Unknown RequestType: '{request.request_type}'")

        return artifact_urls

    def handle_new_branch_fallback(
        self,
        mongo_version: str,
        requested_variant: Optional[str],
        target: DownloadTarget,
        ignore_failed_push: bool,
    ) -> Optional[EvgUrlsInfo]:
        """
        Handle the case a new branch does not have any built artifacts.

        In the case we are looking for artifacts on a new branch that has yet to build any
        artifacts, we will fallback to the master branch and look for the latest artifacts
        built before the branch split off.

        :param mongo_version: Version of mongo to target.
        :param requested_variant: Name of build variant that was requested.
        :param target: Attributes of the build variant to download from.
        :param ignore_failed_push: Whether a failed push should raise an exception.
        :return: Artifact URLs to use for new branch.
        """
        merge_base = self.git_service.get_merge_base_commit(mongo_version)
        if merge_base is None:
            LOGGER.warning("Unable to find merge-base commit", mongo_version=mongo_version)
            return None

        request = RequestTarget(request_type=RequestType.GIT_BRANCH, identifier=BRANCH_FALLBACK)
        return self.find_artifacts(
            request,
            requested_variant,
            target,
            ignore_failed_push,
            fallback_to_master=False,
            starting_commit=merge_base,
        )

    def find_artifact_urls_for_version(
        self,
        version_id: str,
        buildvariant_name: Optional[str],
        target: DownloadTarget,
        ignore_failed_push: bool,
    ) -> Optional[EvgUrlsInfo]:
        """
        Find URLs for downloading artifacts from the given evergreen version.

        :param version_id: Version ID of evergreen version to target.
        :param buildvariant_name: Name of build variant to download from.
        :param target: Details about what platform/edition/architecture to target.
        :param ignore_failed_push: Can a failed push task be ignored.
        :return: Collection of URLs to download artifacts.
        """
        evg_version = self.evg_service.get_version(version_id)
        if evg_version is None:
            return None

        if evg_version.errors:
            LOGGER.warning(
                "Skipping version with errors",
                evg_version_id=evg_version.version_id,
                errors=evg_version.errors,
            )
            return None

        if evg_version.create_time < datetime.now(timezone.utc) - timedelta(
            days=EVERGREEN_LOOKBACK_LIMIT_DAYS
        ):
            LOGGER.warning(
                f"Found evergreen version is older than {EVERGREEN_LOOKBACK_LIMIT_DAYS} days",
                evg_version_id=evg_version.version_id,
            )
            raise EvergreenVersionIsTooOld

        if not buildvariant_name:
            buildvariant_name = self.infer_build_variant(evg_version, target)
            if buildvariant_name is None:
                LOGGER.warning(
                    "Unable to infer build variant for version",
                    buildvariant_name=buildvariant_name,
                    evg_vesrion_id=evg_version.version_id,
                )
                raise MissingBuildVariantError

        if buildvariant_name not in evg_version.build_variants_map:
            LOGGER.warning(
                "Buildvariant not found in version",
                buildvariant_name=buildvariant_name,
                evg_version_id=evg_version.version_id,
            )
            raise MissingBuildVariantError

        urls = self.evg_service.get_compile_artifact_urls(
            evg_version, buildvariant_name, ignore_failed_push=ignore_failed_push
        )

        if urls is not None:
            return EvgUrlsInfo(
                urls=urls.urls,
                evg_version_id=evg_version.version_id,
                project_identifier=evg_version.project_identifier,
                evg_build_variant=buildvariant_name,
                evg_revision=evg_version.revision,
                is_patch=evg_version.is_patch(),
            )
        return None

    def _collect_completed_futures(
        self, futures: list, futures_results: dict, wait_all: bool = False
    ) -> list:
        """
        Collect results from completed futures.

        :param futures: List of (future, version_id) tuples to check.
        :param futures_results: Dictionary to store results in. Values can be EvgUrlsInfo, None, or Exception.
        :param wait_all: If True, wait for all futures to complete. If False, only check already-done futures.
        :return: List of remaining futures that aren't done yet.
        """
        remaining_futures = []
        for future, version_id in futures:
            if wait_all or future.done():
                try:
                    urls = future.result()
                    futures_results[version_id] = urls
                except Exception as e:
                    # Store the exception to be raised in iteration order
                    futures_results[version_id] = e
            else:
                remaining_futures.append((future, version_id))
        return remaining_futures

    def _process_results_in_order(
        self, version_queue: collections.deque, futures_results: dict, executor: ThreadPoolExecutor
    ) -> Optional[EvgUrlsInfo]:
        """
        Process version results in order and return first successful match.

        :param version_queue: Queue of version IDs in iteration order.
        :param futures_results: Dictionary of version_id -> result (can be EvgUrlsInfo, None, or Exception).
        :param executor: ThreadPoolExecutor to shutdown when match is found or exception is raised.
        :return: First successful EvgUrlsInfo, or None if no matches in current results.
        """
        while version_queue and version_queue[0] in futures_results:
            version_id = version_queue.popleft()
            result = futures_results.pop(version_id)

            # If result is an exception, stop all work and raise it
            if isinstance(result, Exception):
                executor.shutdown(wait=False, cancel_futures=True)
                raise result

            # If result has URLs, return it
            if result is not None:
                executor.shutdown(wait=False, cancel_futures=True)
                return result

        return None

    def scan_for_artifact_urls(
        self,
        mongo_project: str,
        requested_variant: Optional[str],
        target: DownloadTarget,
        ignore_failed_push: bool,
        starting_commit: Optional[str] = None,
    ) -> Optional[EvgUrlsInfo]:
        """
        Scan through evergreen version to find the most recent artifacts to download.

        Versions are processed in parallel to improve performance, but results are checked
        in iteration order to ensure the most recent version with artifacts is returned.

        :param mongo_project: Name of mongo project in evergreen.
        :param requested_variant: Name of build variant to download from.
        :param target: Details about what platform/edition/architecture to target.
        :param ignore_failed_push: Can a failed push task be ignored.
        :param starting_commit: Only match versions previous to this commit.
        :return: URLs for artifacts in most recent version found.
        """
        found_starting_commit = False

        # HTTPAdapter default connection pool size is 10. Set max workers to 80% to leave headroom.
        # If the pool size changes in the future, this should be updated accordingly.
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = []
            version_queue: Deque[str] = collections.deque()
            futures_results: Dict[str, Union[EvgUrlsInfo, Exception, None]] = {}

            for evg_version in self.evg_service.get_version_iterator(mongo_project):
                # If a starting commit was provided, only search after that commit.
                if starting_commit is not None and found_starting_commit is False:
                    if evg_version.revision != starting_commit:
                        continue
                    found_starting_commit = True

                version_queue.append(evg_version.version_id)

                # Submit the version check as a future
                future = executor.submit(
                    self.find_artifact_urls_for_version,
                    evg_version.version_id,
                    requested_variant,
                    target,
                    ignore_failed_push=ignore_failed_push,
                )
                futures.append((future, evg_version.version_id))

                # Check for completed futures and store results
                futures = self._collect_completed_futures(futures, futures_results)

                # Process results in order as they become available
                result = self._process_results_in_order(version_queue, futures_results, executor)
                if result is not None:
                    return result

            # Wait for any remaining futures and process them
            self._collect_completed_futures(futures, futures_results, wait_all=True)
            return self._process_results_in_order(version_queue, futures_results, executor)

        return None

    def infer_build_variant(self, evg_version: Version, target: DownloadTarget) -> Optional[str]:
        """
        Determine what build variant to target.

        :param evg_version: Evergreen version to download from.
        :param target: Details of what download to target.
        :return: Name of build variant to download from.
        """
        evg_project = evg_version.project_identifier
        LOGGER.debug("Found evergreen project", evergreen_project=evg_project)

        version = self.project_to_version(evg_project)
        if version is None:
            LOGGER.warning(
                "Unable to determine version of project; skipping",
                evergreen_project=evg_project,
            )
            raise MissingBuildVariantError

        if not target.is_complete():
            target = self.get_download_target(version, target)

        LOGGER.debug("Searching for build variant", version=version, target=target)
        buildvariant_name = self.setup_repro_config.find_matching_build_variant(target, version)
        LOGGER.debug("Found buildvariant", buildvariant_name=buildvariant_name)
        return buildvariant_name

    def get_download_target(self, mongo_version: str, target: DownloadTarget) -> DownloadTarget:
        """
        Determine the download target that should be used.

        This will infer the platform if it is not specified.

        :param mongo_version: Mongo version being targeted.
        :param target: Download target to use as a base.
        :return: Download target to use.
        """
        target_platform = target.platform
        if target_platform is None:
            target_platform = self.platform_service.infer_platform(target.edition, mongo_version)

        return DownloadTarget(
            edition=target.edition, platform=target_platform, architecture=target.architecture
        )

    @staticmethod
    def project_to_version(project_identifier: str) -> Optional[str]:
        """
        Determine the given version based on the given project identifier.

        :param project_identifier: Project identifier to use.
        :return: Version of given project identifier.
        """
        if project_identifier in NON_VERSION_PROJECTS:
            return project_identifier.replace(MONGO_PROJECT_PREFIX, "")

        version_match = ANY_VERSION_PROJECT_RE.match(project_identifier)
        if version_match is not None:
            return version_match.group(1)

        return None

    def find_artifact_urls_for_commit(
        self,
        commit: str,
        requested_variant: Optional[str],
        target: DownloadTarget,
        ignore_failed_push: bool,
    ) -> Optional[EvgUrlsInfo]:
        """
        Find URLs for downloading artifacts from the given commit hash.

        :param commit: Git commit hash to search for.
        :param requested_variant: Name of build variant to download from.
        :param target: Details about what platform/edition/architecture to target.
        :param ignore_failed_push: Can a failed push task be ignored.
        :return: Collection of URLs to download artifacts.
        """
        LOGGER.debug("Search evergreen projects for commit", commit_hash=commit)
        urls = None
        version_id = None
        evergreen_projects = self.evg_service.get_mongo_projects_prioritized()
        for project in evergreen_projects:
            possible_version_id = f"{project}_{commit}".replace("-", "_")
            LOGGER.debug(
                "Checking project for commit",
                project=project,
                possible_version_id=possible_version_id,
            )

            if self.evg_service.query_version_existence(possible_version_id):
                version_id = possible_version_id
                try:
                    urls = self.find_artifact_urls_for_version(
                        version_id, requested_variant, target, ignore_failed_push
                    )
                    if not urls and RELEASE_VERSION_PROJECT_RE.match(project):
                        staging_project = f"{project}-staging"
                        possible_version_id = f"{staging_project}_{commit}".replace("-", "_")
                        LOGGER.debug(
                            "Commit found in release project but no artifacts found, checking staging project",
                            project=staging_project,
                            possible_version_id=possible_version_id,
                        )
                        if self.evg_service.query_version_existence(possible_version_id):
                            urls = self.find_artifact_urls_for_version(
                                possible_version_id, requested_variant, target, ignore_failed_push
                            )
                except (EvergreenVersionIsTooOld, MissingBuildVariantError):
                    continue
                else:
                    break

        if not version_id:
            raise ValueError(f"Unable to find commit '{commit}' in any evergreen projects")

        return urls


def find_fallback_project(searched_project: str) -> str:
    """
    Find the other project to try when searching on the master branch.

    :param searched_project: Project that has already been searched.
    :return: Other project to search.
    """
    other_project = list(NON_VERSION_PROJECTS.difference({searched_project}))[0]
    LOGGER.info(
        "Could not find expected build variant trying other project",
        searched_project=searched_project,
        other_project=other_project,
    )
    return other_project
