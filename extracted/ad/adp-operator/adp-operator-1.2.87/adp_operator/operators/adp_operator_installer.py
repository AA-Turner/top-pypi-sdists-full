"""目录型算子安装能力。"""
from __future__ import annotations


import ast
import hashlib
import json
import os
import shutil
import stat
import sys
import tokenize
import zipfile
from importlib.metadata import PackageNotFoundError, packages_distributions, version
from pathlib import Path
from typing import Any


class OperatorInstallerMixin:
    """为 AdpOperatorDispatch 提供算子安装和目录扫描。"""

    def _handle_install(self, message, send_event) -> None:
        args = message.get("args", [])
        kwargs = message.get("kwargs", {})
        if len(args) != 1 or kwargs or not isinstance(args[0], str):
            send_event({
                "type": "call_error",
                "status": "error",
                "error": "install 只接受一个文件名参数",
            })
            return
        send_event({"type": "call_ack", "status": "running", "method": "install"})
        try:
            config = self._client.executor.operator_config
            workspace = Path(config["module_file"]).parent.resolve()
            with self._install_lock:
                result = self.install(workspace, args[0])
                self.schedule_operator_reload()
        except Exception as error:
            send_event({"type": "call_error", "status": "error", "error": str(error)})
            return
        send_event({
            "type": "call_result",
            "status": "ok",
            "method": "install",
            "result": result,
        })

    @staticmethod
    def _file_hash(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _extract_zip(source: Path, destination: Path) -> None:
        with zipfile.ZipFile(source) as archive:
            for member in archive.infolist():
                relative = Path(member.filename)
                if "__MACOSX" in relative.parts or relative.name == ".DS_Store":
                    continue
                mode = member.external_attr >> 16
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError(f"zip 包含非法路径: {member.filename}")
                if stat.S_ISLNK(mode):
                    raise ValueError(f"zip 不允许符号链接: {member.filename}")
                target = (destination / relative).resolve()
                if not target.is_relative_to(destination):
                    raise ValueError(f"zip 文件超出安装目录: {member.filename}")
                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as input_file, target.open("wb") as output_file:
                    shutil.copyfileobj(input_file, output_file)

    @staticmethod
    def _archive_root(staging: Path, filename: str) -> tuple[Path, str]:
        entries = list(staging.iterdir())
        if len(entries) == 1 and entries[0].is_dir():
            return entries[0], entries[0].name
        directory_name = Path(filename).stem
        if not directory_name or directory_name in {".", ".."}:
            raise ValueError("zip 文件名不能作为算子目录名")
        return staging, directory_name

    @staticmethod
    def _read_zip_operator_info(source_root: Path) -> list[dict[str, Any]]:
        metadata_path = source_root / "operator.json"
        if not metadata_path.is_file():
            raise ValueError("zip 算子目录缺少 operator.json")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        operators = metadata if isinstance(metadata, list) else [metadata]
        if not operators or any(not isinstance(item, dict) for item in operators):
            raise ValueError("operator.json 必须是算子对象或非空算子数组")

        normalized = []
        for operator in operators:
            for field in ("name", "module_name", "module_file"):
                if not isinstance(operator.get(field), str) or not operator[field]:
                    raise ValueError(f"operator.json 缺少有效字段: {field}")
            relative_path = Path(operator["module_file"])
            if relative_path.is_absolute():
                raise ValueError("operator.json 的 module_file 必须是相对路径")
            source_file = (source_root / relative_path).resolve()
            if not source_file.is_relative_to(source_root) or not source_file.is_file():
                raise ValueError(f"算子文件不存在: {relative_path}")
            normalized.append(dict(operator))
        return normalized

    def _find_module_directory(self, module_name: str) -> Path | None:
        matches = []
        for metadata_path in sorted(self.operator_directory[0].glob("*/operator.json")):
            if metadata_path.parent.name.startswith("."):
                continue
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            operators = metadata if isinstance(metadata, list) else [metadata]
            if any(operator.get("module_name") == module_name for operator in operators):
                matches.append(metadata_path.parent)
        if len(matches) > 1:
            raise ValueError(f"module_name 存在多个算子目录: {module_name}")
        return matches[0] if matches else None

    @staticmethod
    def _normalize_zip_operator_info(
        operators: list[dict[str, Any]],
        destination: Path,
    ) -> list[dict[str, Any]]:
        return [
            {
                **operator,
                "module_file": str(destination / operator["module_file"]),
            }
            for operator in operators
        ]

    @staticmethod
    def _is_operator_class(node: ast.ClassDef) -> bool:
        return any(
            (
                isinstance(base, ast.Name)
                and base.id in {"OperatorABC", "ADPOperator"}
            )
            or (
                isinstance(base, ast.Attribute)
                and base.attr in {"OperatorABC", "ADPOperator"}
            )
            for base in node.bases
        )

    @staticmethod
    def _module_name(source_path: Path, source_root: Path) -> str:
        relative = source_path.relative_to(source_root).with_suffix("")
        parts = list(relative.parts)
        if parts[-1] == "__init__":
            parts.pop()
        if not parts or any(not part.isidentifier() for part in parts):
            raise ValueError(f"Python 模块路径无效: {relative}")
        return ".".join(parts)

    @staticmethod
    def _dependencies(tree: ast.AST, source_root: Path) -> list[str]:
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules.add(node.module.split(".")[0])

        distributions = packages_distributions()
        dependencies = set()
        for module in modules - sys.stdlib_module_names - set(sys.builtin_module_names):
            if any(
                (root / f"{module}.py").is_file() or (root / module).is_dir()
                for root in (source_root, Path(__file__).resolve().parents[2])
            ):
                continue
            for package in distributions.get(module, [module]):
                if package.lower().replace("_", "-") == "open-dataflow":
                    continue
                try:
                    dependencies.add(f"{package}=={version(package)}")
                except PackageNotFoundError:
                    dependencies.add(package)
        return sorted(dependencies)

    @staticmethod
    def _class_bool_attribute(
        node: ast.ClassDef,
        name: str,
        default: bool,
    ) -> bool:
        for statement in node.body:
            if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
                continue
            targets = (
                statement.targets
                if isinstance(statement, ast.Assign)
                else [statement.target]
            )
            if not any(
                isinstance(target, ast.Name) and target.id == name
                for target in targets
            ):
                continue
            value = statement.value
            if isinstance(value, ast.Constant) and isinstance(value.value, bool):
                return value.value
        return default

    @classmethod
    def _generate_operator_info(
        cls,
        source_root: Path,
        module_root: Path | None = None,
        require_operator: bool = True,
    ) -> list[dict[str, Any]]:
        operators = []
        for source_path in sorted(source_root.rglob("*.py")):
            if any(
                part.startswith(".") or part == "__pycache__"
                for part in source_path.relative_to(source_root).parts
            ):
                continue
            try:
                with tokenize.open(source_path) as source_file:
                    tree = ast.parse(source_file.read(), filename=str(source_path))
                updated_time = source_path.stat().st_mtime
            except FileNotFoundError:
                # 目录监听期间文件可能在枚举后被删除，直接丢弃该文件。
                continue
            classes = [
                node
                for node in tree.body
                if isinstance(node, ast.ClassDef) and cls._is_operator_class(node)
            ]
            if not classes:
                continue
            dependencies = cls._dependencies(tree, source_root)
            module_name = cls._module_name(source_path, module_root or source_root)
            for operator_class in classes:
                has_background = any(
                    isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and statement.name == "background"
                    for statement in operator_class.body
                )
                operators.append({
                    "name": operator_class.name,
                    "module_name": module_name,
                    "module_file": str(source_path),
                    "file_updated_time": updated_time,
                    "dependencies": dependencies,
                    "multiple_generations": cls._class_bool_attribute(
                        operator_class,
                        "multiple_generations",
                        not has_background,
                    ),
                    "generation_isolated_workspace": cls._class_bool_attribute(
                        operator_class,
                        "generation_isolated_workspace",
                        True,
                    ),
                    "generation_auto_start": cls._class_bool_attribute(
                        operator_class,
                        "generation_auto_start",
                        True,
                    ),
                })
        if require_operator and not operators:
            raise ValueError("文件中没有继承 OperatorABC 的算子")
        return operators

    def scan(self) -> list[dict[str, Any]]:
        with self._install_lock:
            if not self.operator_config_path.is_file():
                self._write_operator_config()
            operators = json.loads(
                self.operator_config_path.read_text(encoding="utf-8")
            )
        if not isinstance(operators, list) or any(
            not isinstance(operator, dict) for operator in operators
        ):
            raise ValueError(f"算子配置必须是对象数组: {self.operator_config_path}")
        return operators

    def _load_installed_operators(self) -> list[dict[str, Any]]:
        operators = []
        seen = set()
        for directory in self.operator_directory:
            for operator in self._load_directory_operators(directory):
                if operator["name"] not in seen:
                    seen.add(operator["name"])
                    operators.append(operator)
        return operators

    def _load_directory_operators(self, directory: Path) -> list[dict[str, Any]]:
        operators = self._generate_operator_info(
            directory,
            module_root=(
                self.root
                if directory.is_relative_to(self.root)
                else directory
            ),
            require_operator=False,
        )
        configured = {
            (operator["name"], operator["module_name"]): operator
            for operator in operators
        }
        for metadata_path in sorted(directory.glob("*/operator.json")):
            if metadata_path.parent.name.startswith("."):
                continue
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                continue
            items = metadata if isinstance(metadata, list) else [metadata]
            if any(not isinstance(item, dict) for item in items):
                raise ValueError(f"算子信息必须是对象或数组: {metadata_path}")
            for operator in items:
                module_file = operator.get("module_file")
                if not isinstance(module_file, str) or not Path(module_file).is_file():
                    continue
                configured[(operator["name"], operator["module_name"])] = operator
        return [{**operator, "operator_directory": str(directory)} for operator in configured.values()]

    def _write_operator_config(
        self,
        operators: list[dict[str, Any]] | None = None,
    ) -> None:
        if operators is None:
            operators = self._load_installed_operators()
        content = json.dumps(operators, ensure_ascii=False, indent=2) + "\n"
        if (
            self.operator_config_path.is_file()
            and self.operator_config_path.read_text(encoding="utf-8") == content
        ):
            return
        temporary = self.operator_config_path.with_suffix(".json.tmp")
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(self.operator_config_path)

    def install(self, workspace: Path, filename: str) -> dict[str, Any]:
        workspace = workspace.resolve()
        source = (workspace / filename).resolve()
        if not source.is_relative_to(workspace) or not source.is_file():
            raise ValueError(f"上传文件不存在: {filename}")
        if source.suffix.lower() not in {".py", ".zip"}:
            raise ValueError("只支持 .py 和 .zip 文件")

        digest = self._file_hash(source)
        staging = self.operator_directory[0] / f".upload.{digest}.{os.getpid()}"
        staging.mkdir()
        try:
            existing_directory = None
            if source.suffix.lower() == ".zip":
                self._extract_zip(source, staging)
                source_root, _ = self._archive_root(staging, filename)
                for uploaded_archive in source_root.glob("*.zip"):
                    uploaded_archive.unlink()
                zip_operators = self._read_zip_operator_info(source_root)
                module_names = {operator["module_name"] for operator in zip_operators}
                if len(module_names) != 1:
                    raise ValueError("一个 zip 算子包只能包含一个 module_name")
                module_name = next(iter(module_names))
                if any(not part.isidentifier() for part in module_name.split(".")):
                    raise ValueError(f"module_name 不能作为算子目录名: {module_name}")
                directory_name = module_name
                existing_directory = self._find_module_directory(module_name)
            else:
                shutil.copy2(source, staging / source.name)
                source_root, directory_name = staging, source.stem
            destination = (self.operator_directory[0] / directory_name).resolve()
            if not destination.is_relative_to(self.operator_directory[0]):
                raise ValueError(f"算子目录名无效: {directory_name}")
            if (
                source.suffix.lower() == ".zip"
                and existing_directory is None
                and destination.exists()
            ):
                raise ValueError(f"算子目录已被其他 module_name 使用: {directory_name}")
            if (
                source.suffix.lower() == ".zip"
                and existing_directory is not None
                and existing_directory != destination
                and destination.exists()
            ):
                raise ValueError(f"算子目录已被其他 module_name 使用: {directory_name}")

            if source.suffix.lower() == ".zip":
                operators = self._normalize_zip_operator_info(
                    zip_operators,
                    destination,
                )
            else:
                operators = self._generate_operator_info(source_root)
                for operator in operators:
                    relative_path = Path(operator["module_file"]).relative_to(source_root)
                    operator["module_file"] = str(destination / relative_path)
            (source_root / "operator.json").write_text(
                json.dumps(operators, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            backup = self.operator_directory[0] / f".{directory_name}.backup.{os.getpid()}"
            if destination.exists():
                destination.rename(backup)
            try:
                source_root.rename(destination)
            except BaseException:
                if backup.exists():
                    backup.rename(destination)
                raise
            shutil.rmtree(backup, ignore_errors=True)
            if existing_directory is not None and existing_directory != destination:
                shutil.rmtree(existing_directory)
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        shutil.rmtree(staging, ignore_errors=True)
        self._write_operator_config()
        return {
            "package_id": digest,
            "directory": directory_name,
            "operators": operators,
        }

