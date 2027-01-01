from logging import Logger

from buz.event.strategies.execution_strategy.execution_strategy import ExecutionStrategy


class Worker:
    def __init__(
        self,
        logger: Logger,
        execution_strategy: ExecutionStrategy,
    ) -> None:
        self.__execution_strategy = execution_strategy
        self.__logger = logger

    def start(self) -> None:
        self.__logger.info("Starting buz worker...")
        self.__execution_strategy.start()
        self.__logger.info("Buz worker stopped gracefully")

    def stop(self) -> None:
        self.__logger.info("Stopping buz worker...")
        self.__execution_strategy.stop()
