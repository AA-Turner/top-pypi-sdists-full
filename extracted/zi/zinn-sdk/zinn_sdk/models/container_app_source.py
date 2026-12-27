from enum import StrEnum


class ContainerAppSource(StrEnum):
    IMPORT_HEROKU = "import_heroku"
    IMPORT_NETLIFY = "import_netlify"
    IMPORT_RENDER = "import_render"
    IMPORT_VERCEL = "import_vercel"
    README_BUTTON = "readme_button"
    STARTER_BOOKING = "starter_booking"
    STARTER_CONTACT = "starter_contact"
    STARTER_EVENT = "starter_event"
    STARTER_ORDER = "starter_order"
    STARTER_WAITLIST = "starter_waitlist"
    TRIAL = "trial"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
