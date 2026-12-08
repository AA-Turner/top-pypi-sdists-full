# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.amount import Amount
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_info import MarkCodeVerificationInfo


class MarkCodeVerificationRequestItem(BaseObject):
    """
    Данные для проверки кода маркировки конкретного товара (одного кода маркировки).
    """  # noqa: E501

    __mark_code_info = None
    """Код маркировки товара."""  # noqa: E501

    __product_group = None
    """Идентификатор товарной группы, к которой относится товар."""  # noqa: E501

    __price = None
    """Цена товара, по которой планируется продажа."""  # noqa: E501

    @property
    def mark_code_info(self):
        """
        Возвращает mark_code_info модели MarkCodeVerificationRequestItem.

        :return: mark_code_info модели MarkCodeVerificationRequestItem.
        :rtype: MarkCodeVerificationInfo
        """
        return self.__mark_code_info

    @mark_code_info.setter
    def mark_code_info(self, value):
        """
        Устанавливает mark_code_info модели MarkCodeVerificationRequestItem.

        :param value: mark_code_info модели MarkCodeVerificationRequestItem.
        :type value: MarkCodeVerificationInfo
        """
        if value is None:
            raise ValueError("Invalid value for `mark_code_info`, must not be `None`")  # noqa: E501
        if isinstance(value, dict):
            self.__mark_code_info = MarkCodeVerificationInfo(value)
        elif isinstance(value, MarkCodeVerificationInfo):
            self.__mark_code_info = value
        else:
            raise TypeError('Invalid mark_code_info value type')

    @property
    def product_group(self):
        """
        Возвращает product_group модели MarkCodeVerificationRequestItem.

        :return: product_group модели MarkCodeVerificationRequestItem.
        :rtype: int
        """
        return self.__product_group

    @product_group.setter
    def product_group(self, value):
        """
        Устанавливает product_group модели MarkCodeVerificationRequestItem.

        :param value: product_group модели MarkCodeVerificationRequestItem.
        :type value: int
        """
        if value is None:
            self.__product_group = None
        elif isinstance(value, int) and not isinstance(value, bool):
            self.__product_group = value
        else:
            raise TypeError('Invalid product_group value type')

    @property
    def price(self):
        """
        Возвращает price модели MarkCodeVerificationRequestItem.

        :return: price модели MarkCodeVerificationRequestItem.
        :rtype: Amount
        """
        return self.__price

    @price.setter
    def price(self, value):
        """
        Устанавливает price модели MarkCodeVerificationRequestItem.

        :param value: price модели MarkCodeVerificationRequestItem.
        :type value: Amount
        """
        if value is None:
            self.__price = None
        elif isinstance(value, dict):
            self.__price = Amount(value)
        elif isinstance(value, Amount):
            self.__price = value
        else:
            raise TypeError('Invalid price value type')
