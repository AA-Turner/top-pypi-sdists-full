# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.amount import Amount
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_info import MarkCodeVerificationInfo
from yookassa.domain.models.mark_code_verification_data.response.mark_code_verification_result import \
    MarkCodeVerificationResult


class MarkCodeVerificationResultItem(BaseObject):
    """
    Результат проверки кода маркировки конкретного товара (одного кода маркировки).
    """  # noqa: E501

    __mark_code_info = None
    """Код маркировки, который вы отправили на проверку в разрешительном режиме."""  # noqa: E501

    __product_group = None
    """Идентификатор товарной группы, к которой относится товар."""  # noqa: E501

    __price = None
    """Цена товара, которую вы передали в запросе на создание проверки кодов маркировки."""  # noqa: E501

    __result = None
    """Результат проверки кода маркировки."""  # noqa: E501

    @property
    def mark_code_info(self):
        """
        Возвращает mark_code_info модели MarkCodeVerificationResultItem.

        :return: mark_code_info модели MarkCodeVerificationResultItem.
        :rtype: MarkCodeVerificationInfo
        """
        return self.__mark_code_info

    @mark_code_info.setter
    def mark_code_info(self, value):
        """
        Устанавливает mark_code_info модели MarkCodeVerificationResultItem.

        :param value: mark_code_info модели MarkCodeVerificationResultItem.
        :type value: MarkCodeVerificationInfo
        """
        if value is None:
            raise ValueError("Invalid value for `mark_code_info`, must not be `None`")  # noqa: E501
        if isinstance(value, dict):
            self.__mark_code_info = MarkCodeVerificationInfo(value)
        elif isinstance(value, MarkCodeVerificationInfo):
            self.__mark_code_info = value
        else:
            self.__mark_code_info = value

    @property
    def product_group(self):
        """
        Возвращает product_group модели MarkCodeVerificationResultItem.

        :return: product_group модели MarkCodeVerificationResultItem.
        :rtype: int
        """
        return self.__product_group

    @product_group.setter
    def product_group(self, value):
        """
        Устанавливает product_group модели MarkCodeVerificationResultItem.

        :param value: product_group модели MarkCodeVerificationResultItem.
        :type value: int
        """
        self.__product_group = value

    @property
    def price(self):
        """
        Возвращает price модели MarkCodeVerificationResultItem.

        :return: price модели MarkCodeVerificationResultItem.
        :rtype: Amount
        """
        return self.__price

    @price.setter
    def price(self, value):
        """
        Устанавливает price модели MarkCodeVerificationResultItem.

        :param value: price модели MarkCodeVerificationResultItem.
        :type value: Amount
        """
        if value is None:
            self.__price = None
        elif isinstance(value, dict):
            self.__price = Amount(value)
        elif isinstance(value, Amount):
            self.__price = value
        else:
            self.__price = value

    @property
    def result(self):
        """
        Возвращает result модели MarkCodeVerificationResultItem.

        :return: result модели MarkCodeVerificationResultItem.
        :rtype: MarkCodeVerificationResult
        """
        return self.__result

    @result.setter
    def result(self, value):
        """
        Устанавливает result модели MarkCodeVerificationResultItem.

        :param value: result модели MarkCodeVerificationResultItem.
        :type value: MarkCodeVerificationResult
        """
        if value is None:
            raise ValueError("Invalid value for `result`, must not be `None`")  # noqa: E501
        if isinstance(value, dict):
            self.__result = MarkCodeVerificationResult(value)
        elif isinstance(value, MarkCodeVerificationResult):
            self.__result = value
        else:
            self.__result = value
