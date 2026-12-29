from enum import StrEnum


class ContainerReleaseOutcomeCrashType0Kind(StrEnum):
    EXITED = "exited"
    HEALTH_CHECK = "health_check"
    IMAGE_PULL = "image_pull"
    NOT_LISTENING = "not_listening"
    OTHER = "other"
    OUT_OF_MEMORY = "out_of_memory"
    STARTING = "starting"
    WAITING_ROOM = "waiting_room"

    def __str__(self) -> str:
        return str(self.value)
