def serve(*args, **kwargs):
    """延迟加载 C2C 运行时，避免执行子进程导入包时初始化底层。"""
    from adp_operator.c2c.main import serve as start_service

    return start_service(*args, **kwargs)


__all__ = ["serve"]
