# -*- coding: utf-8 -*-


class MarkCodeGrayZoneStatus:
    """
    Признак принадлежности табачной продукции к серой зоне.

    Возможные значения:

    * in_gray_zone — товар в серой зоне;
    * not_in_gray_zone — товар не в серой зоне.
    """  # noqa: E501

    """
    Список допустимых значений
    """
    IN_GRAY_ZONE = 'in_gray_zone'
    """Товар в серой зоне."""

    NOT_IN_GRAY_ZONE = 'not_in_gray_zone'
    """Товар не в серой зоне."""

    UNKNOWN = 'unknown'
    """Неизвестное значение."""
