# -*- coding: utf-8 -*-


class MarkCodeTrackingStatus:
    """
    Статус контроля прослеживаемости товара.

    Возможные значения:

    * enabled — контроль включен;
    * disabled — контроль выключен.
    """  # noqa: E501

    """
    Список допустимых значений
    """
    ENABLED = 'enabled'
    """Контроль включен."""

    DISABLED = 'disabled'
    """Контроль выключен."""

    UNKNOWN = 'unknown'
    """Неизвестное значение."""
