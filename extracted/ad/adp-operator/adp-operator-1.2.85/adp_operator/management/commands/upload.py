import ast
import logging
import os
import time
from pathlib import Path
from typing import Any

import requests

from adp_operator.management.commands.common import (
    OPS_URI,
    load_licence_data,
    load_token_from_file,
    make_authenticated_request,
)


logger = logging.getLogger(__name__)


def _class_metadata(file_content: str) -> list[dict[str, Any]]:
    classes = []
    tree = ast.parse(file_content)
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue

        decorator_found = None
        for decorator in node.decorator_list:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            if not isinstance(target, ast.Attribute) or target.attr != "register":
                continue
            if not isinstance(target.value, ast.Name):
                continue
            if target.value.id == "PROMPT_REGISTRY":
                suffix = "()" if isinstance(decorator, ast.Call) else ""
                decorator_found = f"@{target.value.id}.register{suffix}"
                break

        base_classes = []
        for base in node.bases:
            if isinstance(base, ast.Name):
                base_classes.append(base.id)
            elif isinstance(base, ast.Attribute):
                base_classes.append(ast.unparse(base))

        is_operator_subclass = "OperatorABC" in base_classes
        classes.append(
            {
                "name": node.name,
                "is_decorated": decorator_found is not None,
                "decorator": decorator_found,
                "is_operator_subclass": is_operator_subclass,
                "base_classes": base_classes,
                "requirements": {
                    "needs_registry_decorator": False,
                    "needs_operator_abc": True,
                    "is_correct": is_operator_subclass,
                },
            }
        )
    return classes


def upload_operator(file_path: str, overwrite: bool = False) -> dict[str, Any]:
    logger.info("开始上传操作: %s", file_path)
    source_path = Path(file_path)
    if not source_path.exists():
        logger.error("文件不存在: %s", file_path)
        return {
            "success": False,
            "error": f"文件不存在: {file_path}",
            "message": "上传失败，源文件不存在",
        }

    file_size = source_path.stat().st_size
    file_content = source_path.read_text(encoding="utf-8")
    classes = _class_metadata(file_content)
    licence_data = load_licence_data()
    response = make_authenticated_request(
        "post",
        url=f"{OPS_URI}/upload_operator/",
        json={
            "filename": os.path.basename(file_path),
            "file_size": file_size,
            "file_content": file_content,
            "licence_data": licence_data,
            "classes": classes[0] if classes else {},
            "overwrite": overwrite,
        },
    )
    response.raise_for_status()

    operator_id = response.content.decode()
    deploy_response = requests.get(
        f"{licence_data['user_data']['service_url']}api/v2/async_third_party_opeartor",
        params={"operator": operator_id},
        headers={"Authorization": f"Bearer {load_token_from_file()}"},
    )
    deploy_response.raise_for_status()
    print(deploy_response.text)
    return {
        "success": True,
        "source_path": file_path,
        "file_size": file_size,
        "timestamp": time.time(),
        "message": "上传成功",
    }
