"""Helpers for Inactivity."""

from typing import NamedTuple

from django.contrib.auth.models import User
from django.utils.html import format_html

from allianceauth.eveonline.models import EveCharacter
from app_utils.views import image_html


class UserForDisplay(NamedTuple):
    """User with additional information for display."""

    character: EveCharacter | None
    html: str
    icon_url: str
    name: str
    name_with_ticker: str
    user: User

    def has_main(self) -> bool:
        """Return True when this user has a main."""
        return bool(self.character)


def user_for_display(user: User) -> UserForDisplay:
    """Prepare user for display.

    Use main character as default or fallback to username if user has no main.
    """
    character: EveCharacter = user.profile.main_character
    if not character:
        name = name_with_ticker = user.username
        icon_url = EveCharacter.generic_portrait_url(1)  # empty portrait
    else:
        name = character.character_name
        name_with_ticker = f"{name} [{character.corporation_ticker}]"
        icon_url = character.portrait_url()
    html = format_html(
        "{}&nbsp;&nbsp;&nbsp;{}",
        image_html(icon_url, classes=["rounded-circle"], size=32),
        name_with_ticker,
    )
    return UserForDisplay(
        name_with_ticker=name_with_ticker,
        name=name,
        html=html,
        character=character,
        icon_url=icon_url,
        user=user,
    )
