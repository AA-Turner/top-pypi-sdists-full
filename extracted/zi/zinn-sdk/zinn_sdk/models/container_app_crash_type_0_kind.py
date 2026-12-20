from enum import StrEnum


class ContainerAppCrashType0Kind(StrEnum):
    EXITED = "exited"
    IMAGE_PULL = "image_pull"
    NOT_LISTENING = "not_listening"
    OTHER = "other"
    OUT_OF_MEMORY = "out_of_memory"

    def __str__(self) -> str:
        return str(self.value)
