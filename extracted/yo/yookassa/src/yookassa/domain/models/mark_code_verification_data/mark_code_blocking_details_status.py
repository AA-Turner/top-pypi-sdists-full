# -*- coding: utf-8 -*-


class MarkCodeBlockingDetailsStatus:
    """
    Наличие блокировки розничной продажи товара.

    Возможные значения:

    * blocked — продажа заблокирована;
    * not_blocked — продажа разрешена.
    """  # noqa: E501

    """
    Список допустимых значений
    """
    BLOCKED = 'blocked'
    """Продажа заблокирована."""

    NOT_BLOCKED = 'not_blocked'
    """Продажа разрешена."""

    UNKNOWN = 'unknown'
    """Неизвестное значение."""
