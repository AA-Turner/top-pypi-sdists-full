# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_decision import MarkCodeVerificationDecision
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_error import MarkCodeVerificationError
from yookassa.domain.models.mark_code_verification_data.response.mark_code_verification_details import \
    MarkCodeVerificationDetails
from yookassa.domain.models.mark_code_verification_data.response.mark_code_product_details import \
    MarkCodeProductDetails


class MarkCodeVerificationResult(BaseObject):
    """
    Детали результата проверки кода маркировки.
    """  # noqa: E501

    __decision = None
    """Решение о возможности продажи по результатам проверки."""  # noqa: E501

    __verification_details = None
    """Данные проверки кода маркировки в разрешительном режиме."""  # noqa: E501

    __product_details = None
    """Информация о товаре по результатам проверки."""  # noqa: E501

    __error = None
    """Ошибка, возникшая при проверке кода маркировки товара."""  # noqa: E501

    @property
    def decision(self):
        """
        Возвращает decision модели MarkCodeVerificationResult.

        :return: decision модели MarkCodeVerificationResult.
        :rtype: str
        """
        return self.__decision

    @decision.setter
    def decision(self, value):
        """
        Устанавливает decision модели MarkCodeVerificationResult.

        :param value: decision модели MarkCodeVerificationResult.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `decision`, must not be `None`")  # noqa: E501
        value = str(value)
        if value not in {getattr(MarkCodeVerificationDecision, _n) for _n in dir(MarkCodeVerificationDecision) if not _n.startswith('_')}:  # noqa: E501
            value = MarkCodeVerificationDecision.UNKNOWN
        self.__decision = value

    @property
    def verification_details(self):
        """
        Возвращает verification_details модели MarkCodeVerificationResult.

        :return: verification_details модели MarkCodeVerificationResult.
        :rtype: MarkCodeVerificationDetails
        """
        return self.__verification_details

    @verification_details.setter
    def verification_details(self, value):
        """
        Устанавливает verification_details модели MarkCodeVerificationResult.

        :param value: verification_details модели MarkCodeVerificationResult.
        :type value: MarkCodeVerificationDetails
        """
        if value is None:
            self.__verification_details = None
        elif isinstance(value, dict):
            self.__verification_details = MarkCodeVerificationDetails(value)
        elif isinstance(value, MarkCodeVerificationDetails):
            self.__verification_details = value
        else:
            self.__verification_details = value

    @property
    def product_details(self):
        """
        Возвращает product_details модели MarkCodeVerificationResult.

        :return: product_details модели MarkCodeVerificationResult.
        :rtype: MarkCodeProductDetails
        """
        return self.__product_details

    @product_details.setter
    def product_details(self, value):
        """
        Устанавливает product_details модели MarkCodeVerificationResult.

        :param value: product_details модели MarkCodeVerificationResult.
        :type value: MarkCodeProductDetails
        """
        if value is None:
            self.__product_details = None
        elif isinstance(value, dict):
            self.__product_details = MarkCodeProductDetails(value)
        elif isinstance(value, MarkCodeProductDetails):
            self.__product_details = value
        else:
            self.__product_details = value

    @property
    def error(self):
        """
        Возвращает error модели MarkCodeVerificationResult.

        :return: error модели MarkCodeVerificationResult.
        :rtype: str
        """
        return self.__error

    @error.setter
    def error(self, value):
        """
        Устанавливает error модели MarkCodeVerificationResult.

        :param value: error модели MarkCodeVerificationResult.
        :type value: str
        """
        if value is None:
            self.__error = None
        else:
            value = str(value)
            if value not in {getattr(MarkCodeVerificationError, _n) for _n in dir(MarkCodeVerificationError) if not _n.startswith('_')}:  # noqa: E501
                value = MarkCodeVerificationError.UNKNOWN
            self.__error = value
