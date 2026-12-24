"""What a new file is by its name: code or config a run cannot be rebuilt without, or something else (review of #7643)."""

from __future__ import annotations

from probe.foundation.key_files import KeyFileKind, get_key_file_kind

from ...code import SKIP_SECRET_DIRS

CODE_SUFFIXES = (
    ".py", ".pyi", ".pyx", ".pxd", ".ipynb", ".sh", ".bash", ".zsh", ".slurm", ".sbatch", ".js", ".jsx", ".mjs", ".cjs",
    ".ts", ".tsx", ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".cu", ".cuh", ".metal", ".rs", ".go", ".java", ".kt",
    ".scala", ".swift", ".rb", ".pl", ".lua", ".jl", ".r", ".cs", ".f90", ".proto", ".sql",
)  # fmt: skip
CONFIG_SUFFIXES = (".yaml", ".yml", ".toml", ".json", ".jsonc", ".json5", ".jsonnet", ".libsonnet", ".ini", ".cfg", ".conf", ".gin")


def is_code_file(path: str) -> bool:
    return path.lower().endswith(CODE_SUFFIXES)


def is_program(path: str) -> bool:
    """Code a run can import or start: a notebook is a page somebody works in, elsewhere mostly a scratch one."""
    return is_code_file(path) and not path.lower().endswith(".ipynb")


def is_code_or_config(path: str) -> bool:
    """Whether a run may need this file. A tool's own key file is neither, whatever its suffix
    (`credentials.json`, `kaggle.json`, `.docker/config.json`): "commit it" is no advice for one."""
    if is_code_file(path):
        return True
    *folders, name = path.split("/")
    is_key_file = get_key_file_kind(name) is KeyFileKind.KEY_FILE or any(
        folder in SKIP_SECRET_DIRS and folder.startswith(".") for folder in folders
    )
    return name.lower().endswith(CONFIG_SUFFIXES) and not is_key_file
