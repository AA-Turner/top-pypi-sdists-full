from asyncio import get_running_loop
from concurrent.futures import ThreadPoolExecutor
from typing import Mapping

from buz.health.async_dependencies_health_checker import AsyncDependenciesHealthChecker
from buz.health.dependencies_health_checker import DependenciesHealthChecker


class ThreadedDependenciesHealthChecker(AsyncDependenciesHealthChecker):
    def __init__(self, checker: DependenciesHealthChecker) -> None:
        self.__checker = checker
        self.__executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="buz-dependencies-health-check")

    async def check(self) -> Mapping[str, bool]:
        return await get_running_loop().run_in_executor(self.__executor, self.__checker.check)
