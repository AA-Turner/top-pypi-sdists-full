from __future__ import annotations

import shutil
import uuid
import zipfile
from pathlib import Path, PurePosixPath


MAX_FRONTEND_FILES = 2048
MAX_FRONTEND_SIZE = 64 * 1024 * 1024


def frontend_archive(source: Path, operator_name: str) -> Path | None:
    candidates = (
        source.with_name(f"{source.stem}.{operator_name}.frontend.zip"),
        source.with_name(f"{source.stem}.frontend.zip"),
    )
    return next((path for path in candidates if path.is_file()), None)


def extract_operator_frontend(
    source: Path,
    working_directory: Path,
    operator_name: str,
) -> None:
    target = working_directory / "frontend"
    if (target / "index.html").is_file():
        return
    archive = frontend_archive(source, operator_name)
    if archive is not None:
        extract_frontend_archive(archive, target)


def extract_frontend_archive(archive: Path, target: Path) -> None:
    temporary = target.parent / f".{target.name}-{uuid.uuid4().hex}"
    total_size = 0
    try:
        with zipfile.ZipFile(archive) as bundle:
            entries = [entry for entry in bundle.infolist() if not entry.is_dir()]
            if len(entries) > MAX_FRONTEND_FILES:
                raise ValueError("节点前端文件数量超过限制")
            for entry in entries:
                relative = PurePosixPath(entry.filename)
                if (
                    relative.is_absolute()
                    or ".." in relative.parts
                    or entry.external_attr >> 16 & 0o170000 == 0o120000
                ):
                    raise ValueError(f"节点前端包含非法路径: {entry.filename}")
                total_size += entry.file_size
                if total_size > MAX_FRONTEND_SIZE:
                    raise ValueError("节点前端解压大小超过 64MB")
                output = temporary.joinpath(*relative.parts)
                output.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(entry) as source_file, output.open("wb") as target_file:
                    shutil.copyfileobj(source_file, target_file, 1024 * 1024)
        if not (temporary / "index.html").is_file():
            raise ValueError(f"节点前端缺少 index.html: {archive}")
        if target.exists():
            raise FileExistsError(f"节点前端目录已存在: {target}")
        temporary.replace(target)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
