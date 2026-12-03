"""本地启动 UniParser，并通过 C2C 发送一次示例运行请求。"""

import uuid
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def run_operator() -> dict[str, Any]:
    load_dotenv(Path(__file__).resolve().parents[2] / ".env.deploy", override=True)

    from adp_operator.c2c import C2CClient
    from adp_operator.c2c.connection import C2CConnection

    pipeline_id = uuid.uuid4().hex
    client = C2CClient({
        "name": "UniParser",
        "module_name": "operators_lib.internal.parser.uniparser.uniparser",
        "module_file": str(Path(__file__).resolve().parents[3] / "operators_lib/internal/parser/uniparser/uniparser.py"),
    }, network="127.0.0.1")
    message = {
        "type": "run",
        "pipeline_id": pipeline_id,
        "operator_name": "UniParser",
        "minio_config": {
            "host": "http://127.0.0.1:9000",  # TODO: 替换成实际对象存储配置
            "bucket_name": "demo",
            "access_key": "demo",
            "access_secret": "demo",
            "ttype": "minio",
        },
        "storage": {
            "pipeline_id": pipeline_id,
            "parent_pipeline_id": uuid.uuid4().hex,
            "input_task_id": 1,
            "output_task_id": 2,
            "page_size": 10000,
            "page_num": 1,
        },
        "config": {
            "init": {},
            "run": {"input_paths": ["./demo.pdf"]},  # TODO: 替换成实际输入文件
        },
    }

    try:
        client.start(blocking=False)
        with C2CConnection.connect(
            "127.0.0.1", client.state.service_port
        ) as connection:
            result = connection.run(message)
            return {"success": result["type"] == "run_result"}
    finally:
        client.stop()
