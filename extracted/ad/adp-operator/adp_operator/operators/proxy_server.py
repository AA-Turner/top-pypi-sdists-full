"""通过 C2C proxy_stream 提供远端 TCP 出站的常驻节点。"""

import sys
from typing import Any

from adp_operator import serve
from adp_operator.c2c.operator import PermanentOperator


class ProxyServer(PermanentOperator):
    c2c_capabilities = ("proxy_egress",)

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Provide TCP egress for a remote ProxyClient over C2C streams."
        return "通过 C2C 二进制流为远端 ProxyClient 提供 TCP 出站。"

    def run(self, storage: Any = None) -> None:
        del storage


if __name__ == "__main__":
    serve(ProxyServer, sys.argv, weight="high")

