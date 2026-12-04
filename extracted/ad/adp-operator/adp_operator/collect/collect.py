from __future__ import annotations

from typing import Optional

from adp_operator.c2c.client import C2CClient
from adp_operator.c2c.operator_loader import operator_config_from_class


class C2CCollect(C2CClient):
    """兼容入口：一个 C2C 底层直接挂载多个业务 Generation。"""

    def __init__(
        self,
        *operator_classes: type,
        node_id: str = "C2CCollect",
        network: Optional[str] = None,
        observer_exempt: Optional[bool] = None,
    ) -> None:
        if not operator_classes:
            raise ValueError("C2CCollect 至少需要一个业务类")
        configs = tuple(
            operator_config_from_class(operator_class)
            for operator_class in operator_classes
        )
        super().__init__(
            *configs,
            node_id=node_id,
            network=network,
            observer_exempt=observer_exempt,
        )

    def serve(self) -> None:
        self.start(blocking=True)
