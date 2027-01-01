from abc import ABC, abstractmethod
from typing import Mapping


class DependenciesHealthChecker(ABC):
    @abstractmethod
    def check(self) -> Mapping[str, bool]:
        pass
