"""直接调用 adp-operator C2C 网络。"""

from pathlib import Path
from typing import Callable, Optional, Union

from adp_operator.c2c.service_discovery import find_adp_operator_service
from adp_operator.c2c.connection import C2CConnection


class ADPOperatorClient:
    def __init__(self, session_link=None) -> None:
        self.session_link = session_link
        if not session_link:
            self.host, self.port, _ = find_adp_operator_service(host='127.0.0.1')
        else:
            self.host, self.port = self.session_link.split(':')

    def _connect(self) -> C2CConnection:
        return C2CConnection.connect(self.host, self.port)

    def list_operators(self) -> list[dict]:
        with self._connect() as session:
            session.send({"type": "scan"})
            response = session.receive()
        if response.get("type") != "scan_ack":
            raise RuntimeError(f"scan 响应类型错误: {response.get('type')}")
        return response["operators"]

    def upload_operator(
            self,
            file_path: Union[str, Path],
            dispatch: str = "AdpExternalDispatch",
    ) -> dict:
        path = Path(file_path)
        if path.suffix.lower() != ".zip":
            raise ValueError("只支持上传 zip 文件")
        if not path.is_file():
            raise FileNotFoundError(path)

        with self._connect() as session:
            remote_path = session.transfer_file(
                dispatch,
                path,
                path.name,
            )
            result = session.call(
                dispatch,
                "install",
                remote_path,
            )
        if result is None:
            raise RuntimeError(f"{dispatch} 节点不存在")
        return result

    def execute_pipeline(
            self,
            run_config: dict,
            on_event: Optional[Callable[[dict], None]] = None,
    ) -> dict:
        with self._connect() as session:
            return session.run({
                "type": "run",
                "operator_name": "AdpOrchestrator",
                "pipeline_id": run_config["pipeline_id"],
                "event_params": {
                    "type": "FLOW",
                },
                "minio_config": run_config["datasets_config"][0]["minio_config"],
                "storage": {
                    "pipeline_id": run_config["pipeline_id"],
                    "parent_pipeline_id": run_config.get("parent_pipeline_id"),
                    "input_task_id": 1,
                    "output_task_id": 2,
                    "page_size": 1,
                    "page_num": 1,
                },
                "config": {
                    "init": {},
                    "run": {"request": run_config},
                },
            }, on_event=on_event)

    def kill_pipeline(self, pipeline_id: str) -> dict:
        response = {
            "type": "kill_ack",
            "pipeline_id": pipeline_id,
            "status": "ok",
            "killed_tasks": 0,
        }
        try:
            with self._connect() as session:
                session.send({"type": "kill", "pipeline_id": pipeline_id})
                response = session.receive()
                session.call("AdpCpuDispatch", "release", pipeline_id)
        except (RuntimeError, ConnectionError, OSError, ValueError):
            pass
        return response


if __name__ == '__main__':
    print(ADPOperatorClient().list_operators())
