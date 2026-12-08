# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject


class MarkCodeVerificationDetails(BaseObject):
    """
    Данные проверки кода маркировки в разрешительном режиме.

    Используются при формировании отраслевого реквизита предмета расчета для чека.
    """  # noqa: E501

    __request_id = None
    """Идентификатор проверки кода маркировки в разрешительном режиме."""  # noqa: E501

    __request_timestamp = None
    """Время проверки кода маркировки в разрешительном режиме."""  # noqa: E501

    @property
    def request_id(self):
        """
        Возвращает request_id модели MarkCodeVerificationDetails.

        :return: request_id модели MarkCodeVerificationDetails.
        :rtype: str
        """
        return self.__request_id

    @request_id.setter
    def request_id(self, value):
        """
        Устанавливает request_id модели MarkCodeVerificationDetails.

        :param value: request_id модели MarkCodeVerificationDetails.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `request_id`, must not be `None`")  # noqa: E501
        self.__request_id = str(value)

    @property
    def request_timestamp(self):
        """
        Возвращает request_timestamp модели MarkCodeVerificationDetails.

        :return: request_timestamp модели MarkCodeVerificationDetails.
        :rtype: str
        """
        return self.__request_timestamp

    @request_timestamp.setter
    def request_timestamp(self, value):
        """
        Устанавливает request_timestamp модели MarkCodeVerificationDetails.

        :param value: request_timestamp модели MarkCodeVerificationDetails.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `request_timestamp`, must not be `None`")  # noqa: E501
        self.__request_timestamp = str(value)
