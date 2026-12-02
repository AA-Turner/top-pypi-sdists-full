from enum import StrEnum


class StaffAppBuildPlatform(StrEnum):
    ANDROID = "android"
    WINDOWS = "windows"

    def __str__(self) -> str:
        return str(self.value)
