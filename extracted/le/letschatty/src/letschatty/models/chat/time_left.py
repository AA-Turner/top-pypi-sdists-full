
from pydantic import BaseModel, SerializerFunctionWrapHandler, model_serializer
from enum import StrEnum
from ..utils.custom_exceptions import ImpossibleError
from ..utils.types.channel_types import Channel
import logging

logger = logging.getLogger("TimeLeftModel")

class TimeLeftStatus(StrEnum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"
    PURPLE = "purple"
    GREY = "grey"

#: Instagram: what the agent reads once both windows (24 h, 7 days after an ad) are over (Instagram TDD §5).
INSTAGRAM_CLOSED_DESCRIPTION = "Se cerró la ventana de Instagram: vas a poder responder cuando te vuelva a escribir"
#: The person never wrote (we only sent the one private message to a comment): there is nothing to wait to reopen.
INSTAGRAM_AWAITING_FIRST_REPLY_DESCRIPTION = "Instagram deja mandar un solo mensaje: vas a poder escribir cuando conteste"


class TimeLeft(BaseModel):
    status: TimeLeftStatus
    hover_description: str
    time_left: str
    #: Instagram: the person has not written yet (only the private of their comment went).
    awaiting_reply: bool = False

    @model_serializer(mode="wrap")
    def _only_say_that_it_awaits(self, handler: SerializerFunctionWrapHandler):
        """Every chat preview carries this window: the flag travels only when it is true."""
        data = handler(self)
        if not self.awaiting_reply:
            data.pop("awaiting_reply", None)
        return data

    @classmethod
    def for_channel(cls, channel: Channel, free_seconds: float, ad_seconds: float, never_wrote: bool = False) -> "TimeLeft":
        """The window of a chat of `channel`. `free_seconds`: until the 24 h window closes; `ad_seconds`: until the
        7 days after an ad close (WhatsApp: the free-template window).

        WhatsApp is `get_time_left`, untouched. Instagram has no templates and no continuous conversation: text can
        be written while EITHER window is open, so it is never `PURPLE`, and 7 days of an ad never raise
        `ImpossibleError` (CB-IG-33)."""
        if channel == Channel.INSTAGRAM:
            return cls._instagram(free_seconds, ad_seconds, never_wrote)
        return cls.get_time_left(
            time_left_for_free_conversation_seconds=free_seconds,
            time_left_for_free_template_window_seconds=ad_seconds,
        )

    @classmethod
    def _instagram(cls, free_seconds: float, ad_seconds: float, never_wrote: bool) -> "TimeLeft":
        seconds = max(free_seconds, ad_seconds)
        if seconds <= 0:
            return TimeLeft(
                status=TimeLeftStatus.GREY,
                hover_description=INSTAGRAM_AWAITING_FIRST_REPLY_DESCRIPTION if never_wrote else INSTAGRAM_CLOSED_DESCRIPTION,
                time_left="Ventana cerrada.",
                awaiting_reply=never_wrote,
            )
        hours = int(seconds / 3600)
        left = f"{hours // 24}d {hours % 24}hs" if hours >= 24 else f"{hours}hs"
        if seconds / 3600 < 1:
            return TimeLeft(
                status=TimeLeftStatus.RED,
                hover_description="Ventana de Instagram: menos de 1hs para responder.",
                time_left="Menos de 1hs",
            )
        return TimeLeft(
            status=TimeLeftStatus.YELLOW if seconds / 3600 < 6 else TimeLeftStatus.GREEN,
            hover_description=f"Ventana de Instagram: {left} restantes para responder.",
            time_left=left,
        )

    @classmethod
    def get_time_left(cls, time_left_for_free_conversation_seconds: float, time_left_for_free_template_window_seconds: float) -> "TimeLeft":
        logger.debug(f"get_time_left: time_left_for_free_conversation_seconds: {time_left_for_free_conversation_seconds} | time_left_for_free_template_window_seconds: {time_left_for_free_template_window_seconds}")
        if time_left_for_free_conversation_seconds  <= 0 and time_left_for_free_template_window_seconds  <= 0:
            return TimeLeft(
                status=TimeLeftStatus.GREY,
                hover_description="Conversación libre finalizada. Envía una plantilla o inicia una Conversación Continua para contactarte con el cliente.",
                time_left="Conversación libre finalizada."
            )
        elif time_left_for_free_conversation_seconds  <= 0 and time_left_for_free_template_window_seconds  > 0:
            return TimeLeft(
                status=TimeLeftStatus.PURPLE,
                hover_description=f"Conversación libre finalizada. Envío de plantillas de marketing sin cargo adicional: {int(time_left_for_free_template_window_seconds / 3600)}hs restantes.",
                time_left=f"{int(time_left_for_free_template_window_seconds / 3600)}hs gratis de conversación continua."
            )
        elif time_left_for_free_conversation_seconds/3600 < 1:
            return TimeLeft(
                status=TimeLeftStatus.RED,
                hover_description=f"Conversación libre: Menos de 1hs restante. \n Envío de plantillas sin cargo adicional: {int(time_left_for_free_template_window_seconds / 3600)}hs restantes.",
                time_left="Menos de 1hs"
            )
        elif time_left_for_free_conversation_seconds/3600 < 6:
            return TimeLeft(
                status=TimeLeftStatus.YELLOW,
                hover_description=f"Conversación libre: {int(time_left_for_free_conversation_seconds/3600)}hs restantes. \n Envío de plantillas sin cargo adicional: {int(time_left_for_free_template_window_seconds / 3600)}hs restantes.",
                time_left=f"{int(time_left_for_free_conversation_seconds/3600)}hs"
            )
        elif time_left_for_free_conversation_seconds/3600 < 24:
            return TimeLeft(
                status=TimeLeftStatus.GREEN,
                hover_description=f"Conversación libre: {int(time_left_for_free_conversation_seconds/3600)}hs restantes. \n Envío de plantillas sin cargo adicional: {int(time_left_for_free_template_window_seconds / 3600)}hs restantes.",
                time_left=f"{int(time_left_for_free_conversation_seconds/3600)}hs"
            )
        else:
            raise ImpossibleError(f"Time left for free conversation or template window is greater than 24hs: {time_left_for_free_conversation_seconds/3600}hs |time left for free template window: {time_left_for_free_template_window_seconds/3600}hs")