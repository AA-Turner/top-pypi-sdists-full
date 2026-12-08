"""Per-client temporary dataset files, with lazy expiration and no background thread."""

import hashlib
import fcntl
import json
import os
import shutil
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from adp_operator.dataset.storage import create_storage, field


class DatasetCache:
    MAX_AGE = 60 * 60

    def __init__(self, client_id="default"):
        identity = hashlib.sha256(client_id.encode("utf-8")).hexdigest()
        self._namespace = Path(tempfile.gettempdir()) / "adp_operator-datasets" / identity
        self._namespace.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Serialize startup/cleanup in this namespace, including between processes.
        with (self._namespace / "cleanup.lock").open("a+") as guard:
            fcntl.flock(guard, fcntl.LOCK_EX)
            self._cleanup_stale_sessions()
            self._temporary_directory = tempfile.TemporaryDirectory(prefix="session-", dir=self._namespace)
            self.directory = Path(self._temporary_directory.name)
            self._owner = (self.directory / "owner.lock").open("a+")
            fcntl.flock(self._owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.metadata_path = self.directory / "datasets.json"
        self._lock = threading.RLock()
        self._lock_depth = 0
        self._owns_directory = True
        self._closed = False
        self._save({})

    @classmethod
    def open_session(cls, directory):
        """Let an operator subprocess use its client's cache without taking ownership."""
        cache = cls.__new__(cls)
        cache.directory = Path(directory)
        cache.metadata_path = cache.directory / "datasets.json"
        cache._lock = threading.RLock()
        cache._lock_depth = 0
        cache._owns_directory = False
        cache._closed = False
        return cache

    @contextmanager
    def _locked(self):
        with self._lock:
            if self._closed:
                raise RuntimeError("数据集缓存已关闭")
            if self._lock_depth == 0:
                self._data_guard = (self.directory / "data.lock").open("a+")
                fcntl.flock(self._data_guard, fcntl.LOCK_EX)
            self._lock_depth += 1
            try:
                yield
            finally:
                self._lock_depth -= 1
                if self._lock_depth == 0:
                    self._data_guard.close()

    def _cleanup_stale_sessions(self):
        for directory in self._namespace.glob("session-*"):
            if not directory.is_dir() or directory.is_symlink():
                continue
            try:
                with (directory / "owner.lock").open("a+") as owner:
                    try:
                        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        # Another live client still owns this session.
                        continue
                    shutil.rmtree(directory)
            except FileNotFoundError:
                continue

    def _load(self):
        if self._closed:
            raise RuntimeError("数据集缓存已关闭")
        return json.loads(self.metadata_path.read_text(encoding="utf-8"))

    def _save(self, records):
        temporary = self.metadata_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.metadata_path)

    def _dataset_directory(self, dataset_id):
        # Keep untrusted IDs inside this client's cache directory.
        return self.directory / hashlib.sha256(dataset_id.encode("utf-8")).hexdigest()

    def cleanup_expired(self):
        """Call on access to remove expired or incomplete datasets and their metadata."""
        with self._locked():
            records = self._load()
            now = time.time()
            for dataset_id, record in list(records.items()):
                if any(
                    now - item["downloaded_at"] >= self.MAX_AGE
                    or not Path(item["path"]).is_file()
                    or Path(item["path"]).stat().st_size != item["size"]
                    for item in record["files"]
                ):
                    directory = self._dataset_directory(dataset_id)
                    if directory.exists():
                        shutil.rmtree(directory)
                    del records[dataset_id]
            # A killed download may have left files without a committed JSON record.
            valid_directories = {self._dataset_directory(dataset_id) for dataset_id in records}
            for directory in self.directory.iterdir():
                if (directory.is_dir() and not directory.is_symlink()
                        and len(directory.name) == 64
                        and all(char in "0123456789abcdef" for char in directory.name)
                        and directory not in valid_directories):
                    shutil.rmtree(directory)
            self._save(records)

    def get_paths(self, dataset_id, datasets_config):
        with self._locked():
            self.cleanup_expired()
            records = self._load()
            if dataset_id in records:
                return self._paths(records[dataset_id])

            dataset = next(
                (item for item in datasets_config or [] if field(item, "id") == dataset_id),
                None,
            )
            if dataset is None:
                raise ValueError(f"input_paths 数据集 ID 未找到: {dataset_id}")
            config = field(dataset, "minio_config")
            objects = field(config, "object_paths")
            if not objects:
                raise ValueError(f"数据集没有可下载文件: {dataset_id}")
            storage = create_storage(config)
            directory = self._dataset_directory(dataset_id)
            directory.mkdir()
            files = []
            filenames = set()
            try:
                for item in objects:
                    object_path = item if isinstance(item, str) else item["path"]
                    filename = os.path.basename(object_path)
                    if not filename or filename in (".", ".."):
                        raise ValueError(f"无效的对象路径: {object_path}")
                    if filename in filenames:
                        raise ValueError(f"数据集存在同名文件: {filename}")
                    filenames.add(filename)
                    path = directory / filename
                    storage.fget_object(field(config, "bucket_name"), object_path, str(path))
                    files.append({
                        "filename": filename,
                        "path": str(path),
                        "size": path.stat().st_size,
                        "downloaded_at": time.time(),
                        "object_path": object_path,
                        "attributes": None if isinstance(item, str) else dict(item),
                    })
                records[dataset_id] = {"id": dataset_id, "files": files}
                self._save(records)
            except Exception:
                shutil.rmtree(directory)
                raise
            return self._paths(records[dataset_id])

    @staticmethod
    def _paths(record):
        return [
            item["path"] if item["attributes"] is None
            else {**item["attributes"], "path": item["path"]}
            for item in record["files"]
        ]

    def close(self):
        with self._lock:
            if self._closed:
                return
            if not self._owns_directory:
                self._closed = True
                return
            with (self._namespace / "cleanup.lock").open("a+") as guard:
                fcntl.flock(guard, fcntl.LOCK_EX)
                self._temporary_directory.cleanup()
                self._owner.close()
                self._closed = True
