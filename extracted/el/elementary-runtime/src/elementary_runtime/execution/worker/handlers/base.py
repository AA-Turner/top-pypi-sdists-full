from abc import ABC, abstractmethod
from typing import ClassVar, Generic, TypeVar

from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.envelope import TaskEnvelope, TaskResultEnvelope

TaskT = TypeVar("TaskT", bound=TaskEnvelope)
ResultT = TypeVar("ResultT", bound=TaskResultEnvelope)


class TaskHandler(ABC, Generic[TaskT, ResultT]):
    task_type: ClassVar[TaskType]

    @abstractmethod
    def handle(self, task: TaskT) -> ResultT: ...
