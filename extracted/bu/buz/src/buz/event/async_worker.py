from logging import Logger
from buz.event.strategies.execution_strategy.async_execution_strategy import AsyncExecutionStrategy


class AsyncWorker:
    def __init__(
        self,
        logger: Logger,
        execution_strategy: AsyncExecutionStrategy,
    ) -> None:
        self.__execution_strategy = execution_strategy
        self.__logger = logger

    async def start(self) -> None:
        self.__logger.info("Starting buz worker...")
        await self.__execution_strategy.start()
        self.__logger.info("Buz worker stopped gracefully")

    def stop(self) -> None:
        self.__logger.info("Stopping buz worker...")
        self.__execution_strategy.request_stop()
