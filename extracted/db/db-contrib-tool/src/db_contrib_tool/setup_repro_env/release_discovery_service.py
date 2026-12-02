"""A service for finding MongoDB releases."""

import http
import json
from abc import ABC, abstractmethod
from enum import Enum
from functools import cmp_to_key
from typing import Any, Dict, List, Optional

import boto3
import botocore
import inject
import requests
import structlog
from packaging.version import parse
from retry import retry

from db_contrib_tool.clients.download_client import DownloadClient
from db_contrib_tool.config import DownloadTarget
from db_contrib_tool.services.platform_service import PlatformService
from db_contrib_tool.setup_repro_env.release_models import (
    BuildMetadataKey,
    DownloadMetadata,
    Release,
    Releases,
)
from db_contrib_tool.setup_repro_env.request_models import (
    ReleaseUrlsInfo,
    RequestTarget,
    RequestType,
)

LOGGER = structlog.get_logger(__name__)
DOWNLOADS_JSON_URL = "https://downloads.mongodb.org/cloud.json"
ATLAS_FEED_BUCKET = "origin-mongodb-server-atlas"
ATLAS_FEED_KEY = "server/feeds/all.json"


class ReleaseSource(str, Enum):
    """Source of MongoDB release metadata."""

    PUBLIC_FEED = "public"  # https://downloads.mongodb.org/cloud.json
    ATLAS_FEED = "atlas"  # s3://origin-mongodb-server-atlas/server/feeds/all.json


class ReleaseFeedProvider(ABC):
    """A provider of MongoDB release metadata."""

    def __init__(self) -> None:
        """Initialize."""
        self._cached_releases: Optional[Releases] = None

    def get_releases(self) -> Releases:
        """Get the list of MongoDB releases, caching the result."""
        if self._cached_releases is None:
            self._cached_releases = Releases.from_json(self._fetch())
        return self._cached_releases

    @abstractmethod
    def _fetch(self) -> Dict[str, Any]:
        """Fetch the raw release metadata json from the feed."""
        raise NotImplementedError


class PublicReleaseFeedProvider(ReleaseFeedProvider):
    """Fetch release metadata from the public downloads feed over HTTP."""

    @retry(tries=3, delay=3)
    def _fetch(self) -> Dict[str, Any]:
        """Fetch release metadata from the public downloads feed over HTTP."""
        LOGGER.info("Fetching public release feed json file", url=DOWNLOADS_JSON_URL)
        response = requests.get(DOWNLOADS_JSON_URL)
        if response.status_code != http.HTTPStatus.OK:
            raise RuntimeError("Http response for release json file was not 200")
        return response.json()


class AtlasReleaseFeedProvider(ReleaseFeedProvider):
    """Fetch release metadata from the Atlas S3 feed.

    Uses the default boto3 credential chain (env vars, ~/.aws, profiles,
    instance role).
    """

    def _fetch(self) -> Dict[str, Any]:
        """Fetch release metadata from the Atlas S3 feed."""
        LOGGER.info(
            "Fetching Atlas release feed json file",
            s3_bucket=ATLAS_FEED_BUCKET,
            object=ATLAS_FEED_KEY,
        )
        try:
            s3 = boto3.client("s3")
            obj = s3.get_object(Bucket=ATLAS_FEED_BUCKET, Key=ATLAS_FEED_KEY)
        except Exception as e:
            raise RuntimeError("Failed to download Atlas release feed json file") from e
        return json.loads(obj["Body"].read())


def release_feed_provider_for(source: ReleaseSource) -> ReleaseFeedProvider:
    """Build the release feed provider matching the given source."""
    if source is ReleaseSource.ATLAS_FEED:
        return AtlasReleaseFeedProvider()
    return PublicReleaseFeedProvider()


class ReleaseDiscoveryService:
    """A service for finding releases."""

    @inject.autoparams()
    def __init__(
        self,
        release_feed_provider: ReleaseFeedProvider,
        platform_service: PlatformService,
    ) -> None:
        """Initialize."""
        self.release_feed_provider = release_feed_provider
        self.platform_service = platform_service

    def find_release_urls(
        self, request: RequestTarget, target: DownloadTarget
    ) -> Optional[ReleaseUrlsInfo]:
        """
        Find release URLs for the given request.

        :param request: Request of mongo instance to find.
        :param target: Attributes of the build to download.
        :return: Links to found releases.
        """
        if not target.is_complete():
            target_platform = self.platform_service.infer_platform()
            target = DownloadTarget(
                architecture=target.architecture, edition=target.edition, platform=target_platform
            )

        build_metadata_key = BuildMetadataKey.from_download_target(target)

        if request.request_type == RequestType.MONGO_LAST_PATCH_VERSION:
            return self._find_reachable_last_patch_release_urls(request, build_metadata_key)

        release = self.find_release(request)
        if release is None:
            LOGGER.info("Release not found", request=request)
            return None

        LOGGER.info("Release found", request=request)
        build = self._find_build(release, build_metadata_key)
        if build is None:
            LOGGER.info("Build not found", build_metadata=build_metadata_key)
            return None

        LOGGER.info("Build found", build_metadata=BuildMetadataKey.from_download_metadata(build))
        return ReleaseUrlsInfo(urls=build.urls, git_hash=release.git_hash)

    def _find_build(self, release: Release, key: BuildMetadataKey) -> Optional[DownloadMetadata]:
        """Match both DSC edition labels in the private Atlas feed, preferring exact matches."""
        build = release.builds.get(key)
        if (
            build is None
            and isinstance(self.release_feed_provider, AtlasReleaseFeedProvider)
            and key.edition in ("atlas", "enterprise")
        ):
            edition = "atlas" if key.edition == "enterprise" else "enterprise"
            build = release.builds.get(
                BuildMetadataKey(arch=key.arch, edition=edition, target=key.target)
            )
        return build

    def _find_reachable_last_patch_release_urls(
        self, request: RequestTarget, build_metadata_key: BuildMetadataKey
    ) -> Optional[ReleaseUrlsInfo]:
        """
        Find release URLs for a last-patch request, skipping candidates whose binary isn't
        actually downloadable yet.

        The release feed can list a version (and its build metadata) before its binary has
        finished propagating from the Atlas rollout to the public on-prem release, so a
        candidate being "published" in the feed doesn't guarantee its binary URL is live.
        Walk candidates newest-to-oldest within the requested series and return the first
        one that is actually reachable. Only used for last-patch requests; every other
        request type keeps resolving through `find_release` unchanged.

        :param request: Request of mongo instance to find.
        :param build_metadata_key: Attributes of the build to download.
        :return: Links to found releases.
        """
        releases = self.release_feed_provider.get_releases()
        candidates = self._last_patch_candidate_versions(releases, request.identifier)

        for version in candidates:
            release = releases.versions.get(version)
            if release is None:
                continue

            build = self._find_build(release, build_metadata_key)
            if build is None:
                LOGGER.info("Build not found", build_metadata=build_metadata_key, version=version)
                continue

            if not build.urls.binary or not self._is_url_reachable(build.urls.binary):
                LOGGER.warning(
                    "Last-patch candidate binary is not reachable yet; trying older patch",
                    requested_version=request.identifier,
                    candidate_version=version,
                    url=build.urls.binary,
                )
                continue

            if version != request.identifier:
                LOGGER.warning(
                    "Exact last-patch version not reachable; falling back to older published "
                    "patch in series",
                    requested_version=request.identifier,
                    resolved_version=version,
                )
            LOGGER.info(
                "Build found",
                build_metadata=BuildMetadataKey.from_download_metadata(build),
                version=version,
            )
            return ReleaseUrlsInfo(urls=build.urls, git_hash=release.git_hash)

        LOGGER.info("No reachable last-patch release found", request=request)
        return None

    @staticmethod
    def _last_patch_candidate_versions(releases: Releases, identifier: str) -> List[str]:
        """
        Get published versions eligible to satisfy a last-patch request, newest first.

        Bounded to the requested tag's series and to versions at or before it, so we never
        select something published after the commit under test (which may not be branch
        HEAD).

        :param releases: Release feed metadata.
        :param identifier: Requested last-patch version, e.g. '8.3.8'.
        :return: Matching versions, sorted descending.
        """
        requested = parse(identifier)
        series = ".".join(identifier.split(".")[:2])
        candidates = [
            version
            for version in releases.versions.keys()
            if version.startswith(series) and parse(version) <= requested
        ]
        candidates.sort(key=cmp_to_key(ReleaseDiscoveryService.compare_versions), reverse=True)
        return candidates

    @staticmethod
    def _is_url_reachable(url: str) -> bool:
        """
        Check whether a URL is actually downloadable.

        The release feed serves HTTP(S) URLs and native `s3://` URIs, and `requests`
        has no adapter for `s3`, so dispatch on scheme as
        `DownloadClient.download_from_url` does. Never raises: callers treat False as
        "try an older patch".

        :param url: URL or URI to check.
        :return: True if the artifact exists and is retrievable.
        """
        try:
            if DownloadClient.is_s3_uri(url):
                bucket, key = DownloadClient.extract_s3_bucket_key_from_uri(url)
                return ReleaseDiscoveryService._is_s3_object_reachable(bucket, key, signed=True)

            if DownloadClient.is_s3_url(url) and not DownloadClient.is_s3_presigned_url(url):
                bucket, key = DownloadClient.extract_s3_bucket_key(url)
                # Unsigned, so the probe works with no credentials configured.
                return ReleaseDiscoveryService._is_s3_object_reachable(bucket, key, signed=False)

            return ReleaseDiscoveryService._is_http_url_reachable(url)
        except Exception as exc:
            LOGGER.debug("Reachability check failed", url=url, error=str(exc))
            return False

    @staticmethod
    @retry(tries=2, delay=2, exceptions=requests.exceptions.RequestException)
    def _is_http_url_reachable(url: str) -> bool:
        """
        Check whether an HTTP(S) URL responds successfully to a HEAD request.

        :param url: URL to check.
        :return: True if the URL responds with a successful status code.
        """
        response = requests.head(url, allow_redirects=True, timeout=10)
        return response.status_code == http.HTTPStatus.OK

    @staticmethod
    def _is_s3_object_reachable(bucket: str, key: str, signed: bool) -> bool:
        """
        Check whether an S3 object exists, using a HEAD request via boto.

        :param bucket: S3 bucket name.
        :param key: S3 object key.
        :param signed: Whether to sign the request with the default credential chain.
        :return: True if the object exists and is readable.
        :raises: botocore ClientError if the object is absent or unreadable.
        """
        if signed:
            s3 = boto3.client("s3")
        else:
            s3 = boto3.client(
                "s3", config=botocore.client.Config(signature_version=botocore.UNSIGNED)
            )
        s3.head_object(Bucket=bucket, Key=key)
        return True

    def find_release(self, request: RequestTarget) -> Optional[Release]:
        """
        Find release given the request target.

        :param request: Request of mongo instance to find.
        :return: Release metadata.
        """
        releases = self.release_feed_provider.get_releases()

        if request.request_type == RequestType.MONGO_RELEASE_VERSION:
            version = self.get_latest_version(
                [
                    version
                    for version in releases.versions.keys()
                    if version.startswith(request.identifier)
                ]
            )
            if version is not None:
                LOGGER.info("Found the latest version", version=version)
                return releases.versions.get(version)

        elif request.request_type == RequestType.MONGO_PATCH_VERSION:
            return releases.versions.get(request.identifier)

        # MONGO_LAST_PATCH_VERSION is handled by `_find_reachable_last_patch_release_urls`
        # (called directly from `find_release_urls`), not here, since it needs the build's
        # binary URL to check reachability before deciding whether to fall back.

        elif request.request_type == RequestType.GIT_COMMIT:
            return releases.git_hashes.get(request.identifier)

        return None

    def get_latest_version(self, versions: List[str]) -> Optional[str]:
        """
        Calculate the latest version number.

        :param versions: List of version numbers.
        :return: The latest version number.
        """
        if len(versions) == 0:
            return None
        versions.sort(key=cmp_to_key(self.compare_versions))
        return versions[-1]

    @staticmethod
    def compare_versions(version_1: str, version_2: str) -> int:
        """
        Compare version strings.

        :param version_1: 1st version string.
        :param version_2: 2nd version string.
        :return: `1` if 1st version is bigger, if 2nd - `-1`, if equals - `0`.
        """
        parsed_version_1 = parse(version_1)
        parsed_version_2 = parse(version_2)
        if parsed_version_1 > parsed_version_2:
            return 1
        if parsed_version_1 < parsed_version_2:
            return -1
        return 0
