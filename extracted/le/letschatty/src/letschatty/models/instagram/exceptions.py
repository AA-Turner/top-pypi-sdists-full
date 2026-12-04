from ..channels.exceptions import ChannelAccountNotFound
from ..utils.custom_exceptions.custom_exceptions import CustomException


class InstagramAccountNotFound(ChannelAccountNotFound):
    def __init__(self, message="Instagram account not found", status_code=404, **context_data):
        super().__init__(message, status_code=status_code, **context_data)


class InstagramAccountTaken(CustomException):
    """The `ig_id` is already live in Chatty (`uniq_live_ig_id`). The use case decides what that means: another
    company → 409 (`ig_cuenta_en_otra_empresa`); the same company → reconnect it."""
    def __init__(self, message="Instagram account is already connected in Chatty", status_code=409, **context_data):
        super().__init__(message, status_code=status_code, **context_data)


class InstagramIdentitiesConflict(CustomException):
    """Two people with DIFFERENT Instagram identities cannot be merged: one person has one identity, and the dropped
    one's Instagram chats would answer the other person's IGSID (`Chat.recipient_identity`). 409."""
    def __init__(self, message="Las dos personas tienen cuentas de Instagram distintas; no se pueden unir",
                 status_code=409, **context_data):
        super().__init__(message, status_code=status_code, **context_data)
