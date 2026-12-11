from enum import StrEnum


class PutSiteFileModeBodyMode(StrEnum):
    VALUE_0 = "0600"
    VALUE_1 = "0640"
    VALUE_2 = "0644"
    VALUE_3 = "0700"
    VALUE_4 = "0750"
    VALUE_5 = "0755"

    def __str__(self) -> str:
        return str(self.value)
