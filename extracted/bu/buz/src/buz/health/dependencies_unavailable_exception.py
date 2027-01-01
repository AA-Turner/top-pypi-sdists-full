from typing import Mapping


class DependenciesUnavailableException(Exception):
    def __init__(self, dependencies: Mapping[str, bool]) -> None:
        self.dependencies = dict(dependencies)
        super().__init__(f"The worker dependencies are not available: {self.dependencies}")
