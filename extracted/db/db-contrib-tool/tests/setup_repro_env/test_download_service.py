"""Unit tests for download_service.py."""

from unittest.mock import MagicMock, call

import pytest

import db_contrib_tool.setup_repro_env.download_service as under_test
from db_contrib_tool.clients.download_client import DownloadClient, DownloadError
from db_contrib_tool.clients.file_service import FileService
from db_contrib_tool.setup_repro_env.release_models import ReleaseUrls


@pytest.fixture()
def download_client():
    download_client = MagicMock(spec_set=DownloadClient)
    return download_client


@pytest.fixture()
def file_service():
    file_service = MagicMock(spec_set=FileService)
    return file_service


@pytest.fixture()
def artifact_download_service(download_client, file_service):
    artifact_download_service = under_test.ArtifactDownloadService(
        download_client=download_client,
        file_service=file_service,
    )
    return artifact_download_service


class TestSetupMongodb:
    def test_urls_should_be_downloaded(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
    ):
        urls = [under_test.DownloadUrl(primary=f"url_{i}") for i in range(3)]

        artifact_download_service.setup_mongodb(
            urls,
            create_symlinks=False,
            install_dir="install_dir",
            link_dir="link_dir",
            bin_suffix="bin-suffix",
        )

        assert download_client.download_from_url.call_count == len(urls)
        for url in urls:
            download_client.download_from_url.assert_any_call(url.primary)

    def test_urls_should_be_retried(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
    ):
        url = under_test.DownloadUrl(primary="url")
        download_client.download_from_url.side_effect = [ValueError(), None]
        artifact_download_service.retry_time_secs = 0.01

        artifact_download_service.setup_mongodb(
            [url],
            create_symlinks=False,
            install_dir="install_dir",
            link_dir="link_dir",
            bin_suffix="bin-suffix",
        )

        assert download_client.download_from_url.call_count == 2
        download_client.download_from_url.assert_has_calls([call(url.primary), call(url.primary)])

    def test_urls_should_fallback(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
    ):
        url = under_test.DownloadUrl(primary="url", fallback="fallback_url")
        download_client.download_from_url.side_effect = [ValueError(), ValueError(), None]
        artifact_download_service.retry_time_secs = 0.01

        artifact_download_service.setup_mongodb(
            [url],
            create_symlinks=False,
            install_dir="install_dir",
            link_dir="link_dir",
            bin_suffix="bin-suffix",
        )

        assert download_client.download_from_url.call_count == 3
        download_client.download_from_url.assert_has_calls(
            [call(url.primary), call(url.primary), call(url.fallback)]
        )

    def test_urls_should_only_be_retried_once_with_fallback(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
    ):
        url = under_test.DownloadUrl(primary="url", fallback="fallback_url")
        download_client.download_from_url.side_effect = ValueError()
        artifact_download_service.retry_time_secs = 0.01

        with pytest.raises(ValueError):
            artifact_download_service.setup_mongodb(
                [url],
                create_symlinks=False,
                install_dir="install_dir",
                link_dir="link_dir",
                bin_suffix="bin-suffix",
            )

        assert download_client.download_from_url.call_count == 4
        download_client.download_from_url.assert_has_calls(
            [call(url.primary), call(url.primary), call(url.fallback), call(url.fallback)]
        )

    def test_windows_should_create_symlinks_without_a_linkdir(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
    ):
        urls = [under_test.DownloadUrl(primary=f"url_{i}") for i in range(3)]
        artifact_download_service.is_windows = True

        link_dir = artifact_download_service.setup_mongodb(
            urls,
            create_symlinks=True,
            install_dir="install_dir",
            link_dir="link_dir",
            bin_suffix="bin-suffix",
        )

        assert link_dir == download_client.symlink_version.return_value
        download_client.symlink_version.assert_called_with("bin-suffix", "install_dir", None)

    def test_non_windows_should_create_symlinks_with_a_linkdir(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
    ):
        urls = [under_test.DownloadUrl(primary=f"url_{i}") for i in range(3)]
        artifact_download_service.is_windows = False

        link_dir = artifact_download_service.setup_mongodb(
            urls,
            create_symlinks=True,
            install_dir="install_dir",
            link_dir="link_dir",
            bin_suffix="bin-suffix",
        )

        assert link_dir == download_client.symlink_version.return_value
        download_client.symlink_version.assert_called_with("bin-suffix", "install_dir", "link_dir")


class TestFindUrlsToDownload:
    @pytest.mark.parametrize(
        "download_binaries,download_symbols,download_artifacts,download_venv,n_expected_urls",
        [
            (True, True, True, True, 4),
            (True, False, True, True, 3),
            (True, True, False, True, 3),
            (True, True, True, False, 3),
            (False, False, False, False, 0),
            (False, False, True, False, 1),
            (False, True, False, False, 1),
            (False, False, False, True, 1),
            (True, False, True, False, 2),
            (False, True, True, False, 2),
        ],
    )
    def test_download_urls_should_return_expected_urls(
        self,
        download_binaries: bool,
        download_symbols: bool,
        download_artifacts: bool,
        download_venv: bool,
        n_expected_urls: int,
        artifact_download_service: under_test.ArtifactDownloadService,
    ):
        urls = {
            "Binaries": "binaries_url",
            "Artifacts": "artifacts_url",
            "mongo-debugsymbols.zip": "symbols_url",
            "Python venv (see included README.txt)": "python_venv_url",
        }
        fallback_urls = None
        download_options = under_test.DownloadOptions(
            download_binaries=download_binaries,
            download_symbols=download_symbols,
            download_artifacts=download_artifacts,
            download_python_venv=download_venv,
            install_dir="",
            link_dir="",
        )

        found_urls = artifact_download_service.find_urls_to_download(
            urls, fallback_urls, download_options
        )

        assert len(found_urls) == n_expected_urls

    def test_download_urls_should_return_expected_urls_with_fallbacks(
        self, artifact_download_service
    ):
        urls = {
            "Binaries": "binaries_url",
            "Artifacts": "artifacts_url",
            "mongo-debugsymbols.zip": "symbols_url",
            "Python venv (see included README.txt)": "python_venv_url",
        }
        fallback_urls = ReleaseUrls(
            binary="fallback_binary_url", debug_symbols="fallback_symbols_url"
        )
        download_options = under_test.DownloadOptions(
            download_binaries=True,
            download_symbols=True,
            download_artifacts=True,
            download_python_venv=True,
            install_dir="",
            link_dir="",
        )

        found_urls = artifact_download_service.find_urls_to_download(
            urls, fallback_urls, download_options
        )

        assert found_urls == [
            under_test.DownloadUrl(primary="binaries_url", fallback="fallback_binary_url"),
            under_test.DownloadUrl(primary="artifacts_url", fallback=None),
            under_test.DownloadUrl(primary="symbols_url", fallback="fallback_symbols_url"),
            under_test.DownloadUrl(primary="python_venv_url", fallback=None),
        ]

    def test_download_urls_should_return_expected_urls_without_fallbacks(
        self, artifact_download_service
    ):
        urls = {
            "Binaries": "binaries_url",
            "Artifacts": "artifacts_url",
            "mongo-debugsymbols.zip": "symbols_url",
            "Python venv (see included README.txt)": "python_venv_url",
        }
        fallback_urls = None
        download_options = under_test.DownloadOptions(
            download_binaries=True,
            download_symbols=True,
            download_artifacts=True,
            download_python_venv=True,
            install_dir="",
            link_dir="",
        )

        found_urls = artifact_download_service.find_urls_to_download(
            urls, fallback_urls, download_options
        )

        assert found_urls == [
            under_test.DownloadUrl(primary="binaries_url", fallback=None),
            under_test.DownloadUrl(primary="artifacts_url", fallback=None),
            under_test.DownloadUrl(primary="symbols_url", fallback=None),
            under_test.DownloadUrl(primary="python_venv_url", fallback=None),
        ]

    @pytest.mark.parametrize(
        "download_binaries,download_symbols,download_artifacts,download_python_venv",
        [
            (True, False, False, False),
            (False, True, False, False),
            (False, False, True, False),
            (False, False, False, True),
        ],
    )
    def test_download_urls_should_raise_exception_for_missing_links(
        self,
        download_binaries: bool,
        download_symbols: bool,
        download_artifacts: bool,
        download_python_venv: bool,
        artifact_download_service: under_test.ArtifactDownloadService,
    ):
        urls = {}
        fallback_urls = None
        download_options = under_test.DownloadOptions(
            download_binaries=download_binaries,
            download_symbols=download_symbols,
            download_artifacts=download_artifacts,
            download_python_venv=download_python_venv,
            install_dir="",
            link_dir="",
        )

        with pytest.raises(DownloadError):
            artifact_download_service.find_urls_to_download(urls, fallback_urls, download_options)


class TestTryDownload:
    def test_try_download_should_download_and_cleanup(
        self,
        artifact_download_service: under_test.ArtifactDownloadService,
        download_client: DownloadClient,
        file_service: FileService,
    ):
        target_url = "http://my.url.com/the_url"
        install_dir = "/a/b/c"
        downloaded_file = "my downloaded file"
        download_client.download_from_url.return_value = downloaded_file

        artifact_download_service.try_download(target_url=target_url, install_dir=install_dir)

        download_client.download_from_url.assert_called_with(target_url)
        download_client.extract_archive.assert_called_with(downloaded_file, install_dir)
        file_service.delete_file(downloaded_file)
