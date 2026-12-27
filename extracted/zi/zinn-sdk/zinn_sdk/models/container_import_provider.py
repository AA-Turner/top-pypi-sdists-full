from enum import StrEnum


class ContainerImportProvider(StrEnum):
    HEROKU = "heroku"
    NETLIFY = "netlify"
    RENDER = "render"
    VERCEL = "vercel"

    def __str__(self) -> str:
        return str(self.value)
