from abc import ABC, abstractmethod
from typing import Mapping


class AsyncDependenciesHealthChecker(ABC):
    @abstractmethod
    async def check(self) -> Mapping[str, bool]:
        pass
