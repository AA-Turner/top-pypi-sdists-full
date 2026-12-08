# -*- coding: utf-8 -*-


class MarkCodeVerificationError:
    """
    Ошибка, возникшая при проверке кода маркировки товара.

    Возможные значения:

    * mark_code_not_found — код маркировки не найден в Честном знаке;
    * invalid_mark_code — неверный формат кода маркировки;
    * general_error — ошибка проверки, причина не детализирована.
    """  # noqa: E501

    """
    Список допустимых значений
    """
    MARK_CODE_NOT_FOUND = 'mark_code_not_found'
    """Код маркировки не найден в Честном знаке."""

    INVALID_MARK_CODE = 'invalid_mark_code'
    """Неверный формат кода маркировки."""

    GENERAL_ERROR = 'general_error'
    """Ошибка проверки, причина не детализирована."""

    UNKNOWN = 'unknown'
    """Неизвестное значение."""
