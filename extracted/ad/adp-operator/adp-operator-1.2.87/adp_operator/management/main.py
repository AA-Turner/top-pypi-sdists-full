import argparse
import logging
import sys

from adp_operator.management.commands.login import login_operator
from adp_operator.management.commands.logs import logs_operator
from adp_operator.management.commands.run import run_operator
from adp_operator.management.commands.upload import upload_operator
from adp_operator.management.commands.serve import serve_operator


logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="ADP运维守护进程 - 操作符管理工具",
        epilog="示例: adp login --username admin --password admin123",
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出模式")
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    login_parser = subparsers.add_parser("login", help="登录到系统")
    login_parser.add_argument("--username", "-u", help="用户名")
    login_parser.add_argument("--password", "-p", help="密码")
    login_parser.add_argument("--system", "-s", help="系统ID")
    login_parser.set_defaults(
        command_handler=lambda args: login_operator(args.username, args.password, args.system),
        result_label="登录结果",
    )

    upload_parser = subparsers.add_parser("upload", help="上传算子文件")
    upload_parser.add_argument("file", help="要上传的文件路径")
    upload_parser.add_argument("--overwrite", "-o", action="store_true", help="覆盖已存在的文件")
    upload_parser.set_defaults(
        command_handler=lambda args: upload_operator(args.file, args.overwrite),
        result_label="上传结果",
    )

    logs_parser = subparsers.add_parser("logs", help="查看运行日志")
    logs_parser.set_defaults(command_handler=lambda args: logs_operator(), result_label=None)

    run_parser = subparsers.add_parser("run", help="本地运行 UniParser 示例")
    run_parser.set_defaults(
        command_handler=lambda args: run_operator(),
        result_label=None,
    )
    serve_parser = subparsers.add_parser("serve", help="启动 adp_operator.operators 中的内置节点")
    serve_parser.add_argument("node", help="内置节点类名，例如 C2CBridgeNode")
    serve_parser.add_argument("node_args", nargs=argparse.REMAINDER, help="传给节点的启动参数")
    serve_parser.set_defaults(
        command_handler=lambda args: serve_operator(args.node, args.node_args),
        result_label=None,
    )
    return parser


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    parser = build_parser()
    args = parser.parse_args()
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    if not hasattr(args, "command_handler"):
        parser.print_help()
        return 1

    try:
        result = args.command_handler(args)
        if args.result_label is not None:
            print(f"{args.result_label}: {result}")
        return 0 if result.get("success") else 1
    except KeyboardInterrupt:
        logger.info("操作被用户中断")
        return 130
    except Exception:
        logger.exception("命令执行失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
