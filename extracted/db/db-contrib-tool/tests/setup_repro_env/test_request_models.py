from typing import Optional

import pytest

import db_contrib_tool.setup_repro_env.request_models as under_test


def build_download_request(
    bin_suffix: str,
    evg_version_id: Optional[str],
    evg_revision: Optional[str],
    evg_is_patch: Optional[bool],
    release_git_hash: Optional[str],
):
    evg_urls_info = None
    if evg_version_id is not None and evg_revision is not None and evg_is_patch is not None:
        evg_urls_info = under_test.EvgUrlsInfo(
            urls={},
            evg_version_id=evg_version_id,
            project_identifier="project_identifier",
            evg_build_variant="dummy_variant",
            evg_revision=evg_revision,
            is_patch=evg_is_patch,
        )

    release_urls_info = None
    if release_git_hash is not None:
        release_urls_info = under_test.ReleaseUrlsInfo(
            urls=under_test.ReleaseUrls(
                binary="binary",
                debug_symbols="debug_symbols",
            ),
            git_hash=release_git_hash,
        )

    return under_test.DownloadRequest(
        bin_suffix=bin_suffix,
        discovery_request=under_test.RequestTarget(
            request_type=under_test.RequestType.MONGO_RELEASE_VERSION,
            identifier="dummy_id",
        ),
        evg_urls_info=evg_urls_info,
        release_urls_info=release_urls_info,
    )


class TestDownloadRequest:
    @pytest.mark.parametrize(
        "request1_args,request2_args",
        [
            (
                ["suffix1", "version1", "git_hash", False, "git_hash"],
                ["suffix1", "version1", "git_hash", False, "git_hash"],
            ),
            (
                ["suffix1", "version1", "git_hash", False, None],
                ["suffix1", "version1", "git_hash", False, None],
            ),
            (
                ["suffix1", None, None, None, "git_hash"],
                ["suffix1", None, None, None, "git_hash"],
            ),
            (
                ["suffix1", "version1", "git_hash", False, None],
                ["suffix1", None, None, None, "git_hash"],
            ),
            (
                ["suffix1", None, None, None, "git_hash"],
                ["suffix1", "version1", "git_hash", False, None],
            ),
            (
                ["suffix1", None, None, None, None],
                ["suffix1", None, None, None, None],
            ),
        ],
    )
    def test_download_requests_are_deduplicated(self, request1_args, request2_args):
        request_1 = build_download_request(*request1_args)
        request_2 = build_download_request(*request2_args)
        assert len({request_1, request_2}) == 1

    @pytest.mark.parametrize(
        "request1_args,request2_args",
        [
            (
                ["suffix1", "version1", "git_hash1", False, "git_hash1"],
                ["suffix1", "version1", "git_hash2", False, "git_hash2"],
            ),
            (
                ["suffix1", "version1", "git_hash1", False, None],
                ["suffix1", "version1", "git_hash2", False, None],
            ),
            (
                ["suffix1", None, None, None, "git_hash1"],
                ["suffix1", None, None, None, "git_hash2"],
            ),
            (
                ["suffix1", "version1", "git_hash1", False, None],
                ["suffix1", None, None, None, "git_hash2"],
            ),
            (
                ["suffix1", None, None, None, "git_hash1"],
                ["suffix1", "version1", "git_hash2", False, None],
            ),
            (
                ["suffix1", "version1", "git_hash", True, "git_hash"],
                ["suffix1", "version1", "git_hash", False, "git_hash"],
            ),
            (
                ["suffix1", "version1", "git_hash", False, "git_hash"],
                ["suffix1", "version1", "git_hash", True, "git_hash"],
            ),
            (
                ["suffix1", "version1", "git_hash", True, None],
                ["suffix1", None, None, None, "git_hash"],
            ),
            (
                ["suffix1", None, None, None, "git_hash"],
                ["suffix1", "version1", "git_hash", True, None],
            ),
        ],
    )
    def test_download_requests_are_not_deduplicated(self, request1_args, request2_args):
        request_1 = build_download_request(*request1_args)
        request_2 = build_download_request(*request2_args)
        assert len({request_1, request_2}) == 2
