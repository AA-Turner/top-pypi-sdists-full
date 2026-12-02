import hashlib
import os
from abc import ABC, abstractmethod
from collections import defaultdict
from math import ceil
from pathlib import Path, PurePosixPath
from typing import Dict, List, Mapping, NamedTuple, Optional, Tuple, Type
from urllib.parse import urlparse

### To create a new upload source
### 1.) Create a new config class that inherits from SourceConfig
### 2.) Create a new uploader class that inherits from FileUploader
### 3.) Update `CONFIG_UPLOADER_MAP` to pair
### 4.) (Optional) Add a default fallback in `_create_uploaders`


class SourceConfig:
    def __init__(self, source_type: str):
        self.type = source_type
        super().__init__()


class LocalSourceConfig(SourceConfig):
    def __init__(self):
        super().__init__("local")


class S3SourceConfig(SourceConfig):
    def __init__(self, aws_profile: Optional[str] = None, aws_region: Optional[str] = None):
        super().__init__("s3")
        self.aws_profile = aws_profile
        self.aws_region = aws_region


class GCSSourceConfig(SourceConfig):
    def __init__(self, gcp_project: Optional[str] = None):
        super().__init__("gcs")
        self.gcp_project = gcp_project


class HFSourceConfig(SourceConfig):
    def __init__(self, token: Optional[str] = None):
        super().__init__("hf")
        self.token = token


class FileInfo(NamedTuple):
    name: str
    size_kb: int
    file_hash: bytes


def _presigned_upload_headers(presigned_url: str, content_type: Optional[str] = None) -> Dict[str, str]:
    headers = {}
    if content_type is not None:
        headers["Content-Type"] = content_type

    hostname = urlparse(presigned_url).hostname or ""
    if hostname.endswith(".blob.core.windows.net"):
        headers["x-ms-blob-type"] = "BlockBlob"

    return headers


class FileUploader(ABC):
    def __init__(self, config: SourceConfig):
        self.config = config
        super().__init__()

    @abstractmethod
    def can_handle(self, file_path: str) -> bool:
        pass

    @abstractmethod
    def upload(
        self, filename: str, file_path: str, presigned_url: str, dir_allowlist: Optional[List[str]] = None
    ) -> FileInfo:
        pass


def get_local_file_path(file_path: str) -> str | None:
    if os.path.splitdrive(file_path)[0]:
        return file_path

    parsed_path = urlparse(file_path)
    if parsed_path.scheme == "file":
        return parsed_path.path
    if not parsed_path.scheme:
        return file_path
    return None


class LocalFileUploader(FileUploader):
    def __init__(self, config: LocalSourceConfig):
        super().__init__(config)

    def can_handle(self, file_path: str) -> bool:
        return get_local_file_path(file_path) is not None

    def upload(
        self, filename: str, file_path: str, presigned_url: str, dir_allowlist: Optional[List[str]] = None
    ) -> FileInfo:
        import requests

        try:
            safe_path = self._validate_local_path(file_path, dir_allowlist or [])

            with open(safe_path, "rb") as f:
                file_data = f.read()

            file_hash = hashlib.sha256(file_data).digest()
            filesize_kb = ceil(os.path.getsize(file_path) / 1024.0)

            put_response = requests.put(
                presigned_url,
                data=file_data,
                headers=_presigned_upload_headers(presigned_url),
            )

            if not 200 <= put_response.status_code < 300:
                raise RuntimeError(
                    f"Failed to upload local file {file_path} to presigned URL: "
                    + f"{put_response.status_code} {put_response.text}"
                )

            return FileInfo(filename, filesize_kb, file_hash)

        except Exception as e:
            raise RuntimeError(f"Failed to upload local file {file_path}: {e}")

    @staticmethod
    def _validate_local_path(path: str, dir_allowlist: List[str]) -> str:
        abs_path = Path(os.path.abspath(path))

        if not abs_path.is_relative_to(os.getcwd()) and not any(
            allowed_dir and abs_path.is_relative_to(allowed_dir) for allowed_dir in dir_allowlist
        ):
            raise ValueError(f"Unsafe file path: {path}")

        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"Local file not found: {path}")

        return str(abs_path)


class S3FileUploader(FileUploader):
    def __init__(self, config: S3SourceConfig):
        super().__init__(config)
        self.s3_client = None

    def can_handle(self, file_path: str) -> bool:
        parsed_path = urlparse(file_path)
        return parsed_path.scheme == "s3"

    def upload(
        self, filename: str, file_path: str, presigned_url: str, dir_allowlist: Optional[List[str]] = None
    ) -> FileInfo:
        import requests

        if self.s3_client is None:
            self._setup_s3_client()

        assert self.s3_client is not None, "Unable to initialize s3 client."
        parsed_path = urlparse(file_path)
        src_bucket = parsed_path.netloc
        src_key = parsed_path.path.lstrip("/")

        try:
            response = self.s3_client.get_object(Bucket=src_bucket, Key=src_key)
            file_data = response["Body"].read()

            file_hash = hashlib.sha256(file_data).digest()
            filesize_kb = ceil(response["ContentLength"] / 1024.0)

            put_response = requests.put(
                presigned_url,
                data=file_data,
                headers=_presigned_upload_headers(
                    presigned_url,
                    response.get("ContentType", "application/octet-stream"),
                ),
            )

            if not 200 <= put_response.status_code < 300:
                raise RuntimeError(
                    f"Failed to upload to presigned URL for {filename}: "
                    + f"{put_response.status_code} {put_response.text}"
                )

            return FileInfo(filename, filesize_kb, file_hash)

        except Exception as e:
            raise RuntimeError(f"Unable to get object from {file_path}. {e}")

    def _setup_s3_client(self):
        try:
            import boto3
        except ImportError:
            raise ImportError("Please install boto3 to enable model registration.")

        aws_profile = getattr(self.config, "aws_profile", None) or os.environ.get("AWS_PROFILE")
        aws_region = getattr(self.config, "aws_region", None) or os.environ.get("AWS_REGION")

        session = boto3.Session(profile_name=aws_profile, region_name=aws_region)
        self.s3_client = session.client("s3")


class GCSFileUploader(FileUploader):
    def __init__(self, config: GCSSourceConfig):
        super().__init__(config)
        self.gcs_client = None

    def can_handle(self, file_path: str) -> bool:
        parsed_path = urlparse(file_path)
        return parsed_path.scheme == "gs"

    def upload(
        self, filename: str, file_path: str, presigned_url: str, dir_allowlist: Optional[List[str]] = None
    ) -> FileInfo:
        if self.gcs_client is None:
            self._setup_gcs_client()

        import requests

        assert self.gcs_client is not None, "Unable to initialize GCS client."
        parsed_path = urlparse(file_path)
        src_bucket = parsed_path.netloc
        src_key = parsed_path.path.lstrip("/")

        try:
            bucket = self.gcs_client.bucket(src_bucket)
            blob = bucket.blob(src_key)
            file_data = blob.download_as_bytes()

            file_hash = hashlib.sha256(file_data).digest()
            filesize_kb = ceil(len(file_data) / 1024.0)

            content_type = blob.content_type or "application/octet-stream"
            put_response = requests.put(
                presigned_url,
                data=file_data,
                headers=_presigned_upload_headers(presigned_url, content_type),
            )

            if not 200 <= put_response.status_code < 300:
                raise RuntimeError(
                    f"Failed to upload to presigned URL for {filename}: "
                    + f"{put_response.status_code} {put_response.text}"
                )

            return FileInfo(filename, filesize_kb, file_hash)
        except Exception as e:
            raise RuntimeError(f"Unable to get object from {file_path}. {e}")

    def _setup_gcs_client(self):
        try:
            from google.cloud import storage  # type: ignore[reportMissingImports]
        except ImportError:
            raise ImportError("Please install google-cloud-storage to enable model registration.")

        project = getattr(self.config, "gcp_project", None) or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self.gcs_client = storage.Client(project=project)


class HFFileUploader(FileUploader):
    def __init__(self, config: HFSourceConfig):
        super().__init__(config)

    def can_handle(self, file_path: str) -> bool:
        parsed_path = urlparse(file_path)
        return parsed_path.scheme == "hf" or "huggingface.co" in file_path

    def upload(
        self, filename: str, file_path: str, presigned_url: str, dir_allowlist: Optional[List[str]] = None
    ) -> FileInfo:
        raise NotImplementedError()


CONFIG_UPLOADER_MAP: Dict[Type[SourceConfig], Type[FileUploader]] = {
    LocalSourceConfig: LocalFileUploader,
    S3SourceConfig: S3FileUploader,
    GCSSourceConfig: GCSFileUploader,
    HFSourceConfig: HFFileUploader,
}


class ModelFileUploader:
    def __init__(self, source_config: Optional[SourceConfig]):
        self.source_config = source_config if source_config else SourceConfig(source_type="")
        self.uploaders = self._create_uploaders()
        super().__init__()

    def _create_uploaders(self) -> List[FileUploader]:
        uploaders: List[FileUploader] = []

        uploader_cls = CONFIG_UPLOADER_MAP.get(type(self.source_config))
        if uploader_cls:
            uploaders.append(uploader_cls(self.source_config))

        existing_types = {type(uploader) for uploader in uploaders}

        for fallback_config_cls, fallback_uploader_cls in [
            (LocalSourceConfig, LocalFileUploader),
            (S3SourceConfig, S3FileUploader),
            (GCSSourceConfig, GCSFileUploader),
        ]:
            if fallback_uploader_cls not in existing_types:
                uploaders.append(fallback_uploader_cls(fallback_config_cls()))  # pyright: ignore[reportArgumentType]

        return uploaders

    def upload_files(
        self,
        file_paths: Dict[str, str],
        model_file_names: List[str],
        presigned_urls: Mapping[str, str],
        dir_allowlist: List[str],
    ) -> Tuple[List[FileInfo], List[FileInfo]]:
        """
        Upload files using appropriate uploaders based on file path schemes.

        Args:
            file_paths: Dict mapping filename -> local_or_s3_path
            model_file_names: List of filenames that are model files
            presigned_urls: Dict mapping filename -> presigned_url
            dir_allowlist: List of allowed directories for local files

        Returns:
            Tuple of (model_uploaded_files, additional_uploaded_files)
        """
        model_uploaded_files: List[FileInfo] = []
        additional_uploaded_files: List[FileInfo] = []

        for filename, file_path in file_paths.items():
            presigned_url = presigned_urls[filename]

            uploader = self._get_uploader_for_path(file_path)
            if not uploader:
                raise ValueError(f"No suitable uploader found for file path: {file_path}")

            file_info = uploader.upload(filename, file_path, presigned_url, dir_allowlist)

            if filename in model_file_names:
                model_uploaded_files.append(file_info)
            else:
                additional_uploaded_files.append(file_info)

        return model_uploaded_files, additional_uploaded_files

    def _get_uploader_for_path(self, file_path: str) -> Optional[FileUploader]:
        for uploader in self.uploaders:
            if uploader.can_handle(file_path):
                return uploader
        return None

    @staticmethod
    def prepare_file_mapping(
        model_paths: List[str],
        additional_files: Optional[List[str]] = None,
        source_dir: Path | None = None,
    ) -> Tuple[Dict[str, str], List[str]]:
        """Map upload names to source paths and report which names are model files.

        Files discovered under the resolved local source directory keep their
        relative paths. In directory mode, every upload name must be unique
        and represent a file in the saved directory. Symlinked subdirectories
        are rejected.
        """
        all_files: Dict[str, str] = defaultdict(str)
        model_file_names: List[str] = []

        if source_dir is not None:
            if not source_dir.is_dir():
                raise ValueError(f"Checkpoint source is not a directory: {source_dir}")
            for file in sorted(source_dir.rglob("*")):
                if file.is_symlink() and file.is_dir():
                    relative_path = file.relative_to(source_dir).as_posix()
                    raise ValueError(f"Checkpoint source contains a symlinked directory: {relative_path}")
                if file.is_file():
                    resolved_file = file.resolve()
                    if not resolved_file.is_relative_to(source_dir):
                        raise ValueError(f"Checkpoint file is outside the source directory: {file}")
                    all_files[file.relative_to(source_dir).as_posix()] = str(resolved_file)
            if not all_files:
                raise ValueError(f"Checkpoint directory contains no files: {source_dir}")

        for model_path in model_paths:
            filename = os.path.basename(model_path)
            if source_dir is not None and filename in all_files:
                raise ValueError(f"Duplicate checkpoint file name: {filename}")
            all_files[filename] = model_path
            model_file_names.append(filename)

        for file_path in additional_files or []:
            filename = os.path.basename(file_path)
            if source_dir is not None and filename in all_files:
                raise ValueError(f"Duplicate checkpoint file name: {filename}")
            all_files[filename] = file_path

        if source_dir is not None:
            for filename in all_files:
                for parent in PurePosixPath(filename).parents:
                    if parent.as_posix() in all_files:
                        raise ValueError(
                            f"Checkpoint path {parent} is both a file and a parent directory of {filename}"
                        )

        return all_files, model_file_names
