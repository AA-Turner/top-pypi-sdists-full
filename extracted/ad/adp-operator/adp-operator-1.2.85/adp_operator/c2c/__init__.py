__all__ = [
    "ActiveOperator",
    "C2CClient",
    "C2CConnection",
    "C2CTransport",
    "C2CNodeRuntime",
    "main",
    "serve",
]


def main(*args, **kwargs):
    from adp_operator.c2c.main import main as start

    return start(*args, **kwargs)


def serve(*args, **kwargs):
    from adp_operator.c2c.main import serve as start

    return start(*args, **kwargs)


def __getattr__(name):
    """按需暴露公共 API，执行进程导入轻量模块时不初始化网络运行时。"""
    if name == "ActiveOperator":
        from adp_operator.c2c.operator import ActiveOperator

        return ActiveOperator
    if name == "C2CClient":
        from adp_operator.c2c.client import C2CClient

        return C2CClient
    if name == "C2CConnection":
        from adp_operator.c2c.connection import C2CConnection

        return C2CConnection
    if name == "C2CTransport":
        from adp_operator.c2c.transport import C2CTransport

        return C2CTransport
    if name == "C2CNodeRuntime":
        from adp_operator.c2c.runtime import C2CNodeRuntime

        return C2CNodeRuntime
    raise AttributeError(name)

