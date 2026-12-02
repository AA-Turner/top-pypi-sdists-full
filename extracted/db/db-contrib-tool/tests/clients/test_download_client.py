"""Unit tests for download_client.py."""

import os
import tempfile
import pytest

import db_contrib_tool.clients.download_client as under_test


@pytest.fixture()
def download_client():
    download_client = under_test.DownloadClient
    return download_client


class TestURLParse:
    @pytest.mark.parametrize(
        "url, expected",
        [
            ("https://mybucket.s3.amazonaws.com/the_url", True),
            ("https://mybucket.s3.us-east-1.amazonaws.com/the_url", True),
            ("https://mybucket.s3.amazonaws.com/the_url?X-Amz-Signature=abc", True),
            ("https://my.url.com/the_url", False),
        ],
    )
    def test_is_s3_url(
        self,
        url: str,
        expected: bool,
        download_client: under_test.DownloadClient,
    ):
        assert download_client.is_s3_url(url) == expected

    @pytest.mark.parametrize(
        "url, expected",
        [
            ("https://mybucket.s3.amazonaws.com/the_url", False),
            ("https://mybucket.s3.us-east-1.amazonaws.com/the_url", False),
            ("https://mybucket.s3.amazonaws.com/the_url?X-Amz-Signature=abc", True),
        ],
    )
    def test_is_s3_presigned_url(
        self,
        url: str,
        expected: bool,
        download_client: under_test.DownloadClient,
    ):
        assert download_client.is_s3_presigned_url(url) == expected

    @pytest.mark.parametrize(
        "url, expected_bucket, expected_key",
        [
            ("https://mybucket.s3.amazonaws.com/the_url", "mybucket", "the_url"),
            ("https://mybucket.s3.us-east-1.amazonaws.com/the/url", "mybucket", "the/url"),
            (
                "https://mybucket.s3.amazonaws.com/the_url?X-Amz-Signature=abc",
                "mybucket",
                "the_url",
            ),
        ],
    )
    def test_extract_s3_bucket_key(
        self,
        url: str,
        expected_bucket: str,
        expected_key: str,
        download_client: under_test.DownloadClient,
    ):
        bucket, key = download_client.extract_s3_bucket_key(url)
        assert bucket == expected_bucket
        assert key == expected_key

    @pytest.mark.parametrize(
        "uri, expected",
        [
            ("s3://mybucket/the/key", True),
            ("s3://origin-mongodb-server-atlas/server-atlas/file.tgz", True),
            ("https://mybucket.s3.amazonaws.com/the_url", False),
            ("https://my.url.com/the_url", False),
        ],
    )
    def test_is_s3_uri(
        self,
        uri: str,
        expected: bool,
        download_client: under_test.DownloadClient,
    ):
        assert download_client.is_s3_uri(uri) == expected

    @pytest.mark.parametrize(
        "uri, expected_bucket, expected_key",
        [
            ("s3://mybucket/the/key", "mybucket", "the/key"),
            (
                "s3://origin-mongodb-server-atlas/server-atlas/file.tgz",
                "origin-mongodb-server-atlas",
                "server-atlas/file.tgz",
            ),
        ],
    )
    def test_extract_s3_bucket_key_from_uri(
        self,
        uri: str,
        expected_bucket: str,
        expected_key: str,
        download_client: under_test.DownloadClient,
    ):
        bucket, key = download_client.extract_s3_bucket_key_from_uri(uri)
        assert bucket == expected_bucket
        assert key == expected_key


class TestDownloadFromUrl:
    def test_s3_uri_uses_boto(
        self, download_client: under_test.DownloadClient, monkeypatch: pytest.MonkeyPatch
    ):
        calls = []

        def fake_boto(bucket, key, output_file):
            calls.append((bucket, key))
            return "/tmp/fake"

        monkeypatch.setattr(download_client, "download_using_boto", staticmethod(fake_boto))
        result = download_client.download_from_url(
            "s3://origin-mongodb-server-atlas/server-atlas/file.tgz"
        )
        assert result == "/tmp/fake"
        assert calls == [("origin-mongodb-server-atlas", "server-atlas/file.tgz")]


class TestCreateSymlink:
    @pytest.mark.skipif(os.name == "nt", reason="Test is for non-Windows systems")
    def test_create_symlink_replaces_existing_directory(self):
        """Test that create_symlink can replace an existing directory with a symlink."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create source file
            source_file = os.path.join(tmpdir, "source")
            with open(source_file, "w") as f:
                f.write("test")

            # Create a directory at the target location
            target_link = os.path.join(tmpdir, "target_link")
            os.makedirs(target_link)
            assert os.path.isdir(target_link)

            # Create symlink should replace the directory
            under_test.create_symlink(source_file, target_link)

            # Verify the directory was replaced with a symlink
            assert os.path.islink(target_link)
            assert os.readlink(target_link) == source_file

    @pytest.mark.skipif(os.name == "nt", reason="Test is for non-Windows systems")
    def test_create_symlink_replaces_existing_symlink(self):
        """Test that create_symlink can replace an existing symlink."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create source files
            source_file1 = os.path.join(tmpdir, "source1")
            source_file2 = os.path.join(tmpdir, "source2")
            with open(source_file1, "w") as f:
                f.write("test1")
            with open(source_file2, "w") as f:
                f.write("test2")

            # Create initial symlink
            target_link = os.path.join(tmpdir, "target_link")
            os.symlink(source_file1, target_link)
            assert os.readlink(target_link) == source_file1

            # Create symlink should replace the existing symlink
            under_test.create_symlink(source_file2, target_link)

            # Verify the symlink was replaced
            assert os.path.islink(target_link)
            assert os.readlink(target_link) == source_file2

    @pytest.mark.skipif(os.name == "nt", reason="Test is for non-Windows systems")
    def test_create_symlink_replaces_symlink_to_directory(self):
        """Test that create_symlink can replace a symlink pointing to a directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a directory and a file
            old_dir = os.path.join(tmpdir, "old_dir")
            os.makedirs(old_dir)
            new_file = os.path.join(tmpdir, "new_file")
            with open(new_file, "w") as f:
                f.write("test")

            # Create symlink to directory
            target_link = os.path.join(tmpdir, "target_link")
            os.symlink(old_dir, target_link)
            assert os.path.islink(target_link)
            assert os.path.isdir(target_link)  # Following the symlink shows it's a dir

            # Create symlink should replace the existing symlink (even though it points to a dir)
            under_test.create_symlink(new_file, target_link)

            # Verify the symlink was replaced
            assert os.path.islink(target_link)
            assert os.readlink(target_link) == new_file
