"""从 JSON 指定的 Python 文件加载算子类。"""

import importlib.util
import inspect
import sys
from pathlib import Path


def operator_config_from_class(operator_class: type) -> dict:
    """把业务类转换成可交给独立 Generation 进程的源码描述。"""
    if not inspect.isclass(operator_class):
        raise TypeError("必须传入算子类")
    source_file = inspect.getsourcefile(operator_class)
    if source_file is None:
        raise ValueError(f"无法获取算子源码文件: {operator_class.__name__}")
    source = Path(source_file).resolve()
    startup_timeout = float(getattr(
        operator_class, "generation_startup_timeout", 30.0,
    ))
    if startup_timeout <= 0:
        raise ValueError("generation_startup_timeout 必须大于 0")
    from adp_operator.c2c.operator import ActiveOperator

    multiple_generations = (
        not issubclass(operator_class, ActiveOperator)
        and not callable(getattr(operator_class, "background", None))
    )
    module_name = operator_class.__module__
    if module_name == "__main__":
        candidates = []
        for entry in sys.path:
            root = Path(entry or ".").resolve()
            try:
                relative = source.relative_to(root).with_suffix("")
            except ValueError:
                continue
            if relative.parts and all(
                part.isidentifier() for part in relative.parts
            ):
                candidates.append(".".join(relative.parts))
        module_name = (
            max(candidates, key=lambda value: value.count("."))
            if candidates else source.stem
        )
    generation_config_fields = tuple(getattr(
        operator_class, "generation_config_fields", (),
    ))
    if any(
        not isinstance(field, str) or not field
        for field in generation_config_fields
    ):
        raise ValueError("generation_config_fields 必须由非空字段名组成")
    return {
        "name": operator_class.__name__,
        "module_name": module_name,
        "module_file": str(source),
        "dependencies": [],
        "generation_startup_timeout": startup_timeout,
        "generation_auto_start": bool(getattr(
            operator_class, "generation_auto_start", True,
        )),
        "multiple_generations": multiple_generations,
        "generation_isolated_workspace": bool(getattr(
            operator_class, "generation_isolated_workspace", True,
        )),
        "observer_exempt": bool(getattr(
            operator_class, "observer_exempt", False,
        )),
        "generation_config": {
            field: getattr(operator_class, field)
            for field in generation_config_fields
        },
    }


def load_operator(config):
    module_name = config["module_name"]
    spec = importlib.util.spec_from_file_location(module_name, config["module_file"])
    if spec is None or spec.loader is None:
        raise ValueError(f"无法加载算子源码: {config['module_file']}（模块 {module_name}）")
    module = importlib.util.module_from_spec(spec)
    previous = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
        operator_class = getattr(module, config["name"])
        if not inspect.isclass(operator_class):
            raise TypeError("name 必须对应算子类")
        return operator_class
    except Exception:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
        raise
