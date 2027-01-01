import os
from pathlib import Path

SERVER_ROOT = Path(os.environ.get("COSMOSFORGE_ROOT", "/data/cosmosforge"))
USERS_DIR = SERVER_ROOT / "users"
RUNS_DIR = SERVER_ROOT / "runs"


def task_root(user: str) -> Path:
    return USERS_DIR / user / "tasks"


def folder_root(user: str) -> Path:
    return USERS_DIR / user / "folders"


def folder_dir(user: str, folder: str) -> Path:
    return folder_root(user) / folder


def task_dir(user: str, task_id: str) -> Path:
    if "/" in task_id:
        folder, name = task_id.split("/", 1)
        return folder_dir(user, folder) / "tasks" / name
    return task_root(user) / task_id


def task_payload_dir(user: str, task_id: str) -> Path:
    return task_dir(user, task_id) / "task"


def run_dir(run_id: str) -> Path:
    return RUNS_DIR / run_id


def report_path(run_id: str) -> Path:
    return run_dir(run_id) / "report.json"
