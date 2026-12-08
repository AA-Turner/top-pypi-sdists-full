# -*- coding: utf-8 -*-


class MarkCodeVerificationCancellationReasonCode:
    """
    Причина отмены проверки.

    Возможные значения:

    * mark_code_verification_expired — превышено время проверки кодов маркировки;
    * general_decline — причина не детализирована.
    """  # noqa: E501

    """
    Список допустимых значений
    """
    MARK_CODE_VERIFICATION_EXPIRED = 'mark_code_verification_expired'
    """Превышено время проверки кодов маркировки."""

    GENERAL_DECLINE = 'general_decline'
    """Причина не детализирована."""

    UNKNOWN = 'unknown'
    """Неизвестное значение."""
