import argparse
import socket
import sys

from adp_operator.c2c.client import C2CClient
from adp_operator.c2c.runtime import C2CNodeRuntime
from adp_operator.c2c.operator_loader import operator_config_from_class


def serve(operator_class: type, argv=None, *, weight=None) -> None:
    if argv is None:
        argv = sys.argv
    config = operator_config_from_class(operator_class)
    main(
        argv=argv[1:] if argv is sys.argv else argv,
        operator_config=config,
        default_weight=weight,
    )


def main(
    argv=None,
    operator_config=None,
    on_client_created=None,
    default_weight=None,
) -> None:
    parser = argparse.ArgumentParser(description="C2C Client v7")
    parser.add_argument("--node-id", "--node_id", dest="node_id", default=None)
    parser.add_argument("--network", default=None)
    parser.add_argument(
        "--weight",
        choices=("low", "medium", "high"),
        default=default_weight,
        help="算子权重：low、medium 或 high",
    )
    args = parser.parse_args(argv)
    if operator_config is None:
        C2CNodeRuntime(args.node_id or socket.gethostname(), args.network).start()
    else:
        client = C2CClient(
            operator_config,
            node_id=args.node_id,
            network=args.network,
            weight=args.weight,
        )
        if on_client_created is not None:
            on_client_created(client)
        client.start()


if __name__ == "__main__":
    main()

