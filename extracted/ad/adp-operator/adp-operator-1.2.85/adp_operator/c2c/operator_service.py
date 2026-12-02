"""根据算子配置启动单个 C2C 算子服务。"""
from __future__ import annotations


import argparse
import json
import logging
import os
import threading
from pathlib import Path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="启动单个算子 C2C 服务")
    parser.add_argument("--operator-name", required=True)
    parser.add_argument("--operator-config-path", required=True)
    args, c2c_argv = parser.parse_known_args(argv)

    operator_config_path = Path(args.operator_config_path).expanduser().resolve()
    operators = json.loads(operator_config_path.read_text(encoding="utf-8"))
    config = next(
        (item for item in operators if item["name"] == args.operator_name),
        None,
    )
    if config is None:
        parser.error(f"算子不存在: {args.operator_name}")

    import adp_operator

    root = Path(adp_operator.__file__).resolve().parent.parent
    logs_directory = root / "logs"
    logs_directory.mkdir(exist_ok=True)
    log_path = logs_directory / f"{args.operator_name}.log"
    os.environ["ADP_OPERATOR_LOG_PATH"] = str(log_path)
    os.environ["ADP_OPERATOR_LOG_NAME"] = args.operator_name

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(logging.Formatter(
        f"%(asctime)s - %(levelname)s - [{args.operator_name}] %(message)s"
    ))
    logging.basicConfig(
        level=logging.INFO,
        handlers=[file_handler, stream_handler],
        force=True,
    )

    from adp_operator.c2c.main import main as start_service

    parent_pid = os.getppid()

    def bind_parent_lifecycle(client) -> None:
        def watch_parent() -> None:
            while not client.stop_event.wait(1):
                if os.getppid() == parent_pid:
                    continue
                logging.info("[调度] 所属 Dispatch 已退出，停止算子服务")
                client.stop_event.set()
                return

        threading.Thread(
            target=watch_parent,
            name=f"c2c-{args.operator_name}-parent-watch",
            daemon=True,
        ).start()

    start_service(
        argv=c2c_argv,
        operator_config=config,
        on_client_created=bind_parent_lifecycle,
    )


if __name__ == "__main__":
    main()
