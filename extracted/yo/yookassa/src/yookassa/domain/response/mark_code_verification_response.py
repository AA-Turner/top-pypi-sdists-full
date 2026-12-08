# -*- coding: utf-8 -*-
from yookassa.domain.common.response_object import ResponseObject
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_status import \
    MarkCodeVerificationStatus
from yookassa.domain.models.mark_code_verification_data.response.mark_code_verification_cancellation_details import \
    MarkCodeVerificationCancellationDetails
from yookassa.domain.models.mark_code_verification_data.response.mark_code_verification_result_item import \
    MarkCodeVerificationResultItem


class MarkCodeVerificationResponse(ResponseObject):
    """
    Объект проверки кодов маркировки.
    """  # noqa: E501

    __id = None
    """Идентификатор проверки кодов маркировки в ЮKassa."""  # noqa: E501

    __status = None
    """Статус проверки кодов маркировки."""  # noqa: E501

    __items = None
    """Результаты проверки кодов маркировки по каждому товару."""  # noqa: E501

    __created_at = None
    """Время создания проверки кодов маркировки."""  # noqa: E501

    __cancellation_details = None
    """Комментарий к статусу canceled: кто отменил проверку и по какой причине."""  # noqa: E501

    @property
    def id(self):
        """
        Возвращает id модели MarkCodeVerificationResponse.

        :return: id модели MarkCodeVerificationResponse.
        :rtype: str
        """
        return self.__id

    @id.setter
    def id(self, value):
        """
        Устанавливает id модели MarkCodeVerificationResponse.

        :param value: id модели MarkCodeVerificationResponse.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `id`, must not be `None`")  # noqa: E501
        self.__id = str(value)

    @property
    def status(self):
        """
        Возвращает status модели MarkCodeVerificationResponse.

        :return: status модели MarkCodeVerificationResponse.
        :rtype: str
        """
        return self.__status

    @status.setter
    def status(self, value):
        """
        Устанавливает status модели MarkCodeVerificationResponse.

        :param value: status модели MarkCodeVerificationResponse.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `status`, must not be `None`")  # noqa: E501
        value = str(value)
        if value not in {getattr(MarkCodeVerificationStatus, _n) for _n in dir(MarkCodeVerificationStatus) if not _n.startswith('_')}:  # noqa: E501
            value = MarkCodeVerificationStatus.UNKNOWN
        self.__status = value

    @property
    def items(self):
        """
        Возвращает items модели MarkCodeVerificationResponse.

        :return: items модели MarkCodeVerificationResponse.
        :rtype: list[MarkCodeVerificationResultItem]
        """
        return self.__items

    @items.setter
    def items(self, value):
        """
        Устанавливает items модели MarkCodeVerificationResponse.

        :param value: items модели MarkCodeVerificationResponse.
        :type value: list[MarkCodeVerificationResultItem]
        """
        if value is None:
            self.__items = None
        elif isinstance(value, list):
            self.__items = [
                MarkCodeVerificationResultItem(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            self.__items = value

    @property
    def created_at(self):
        """
        Возвращает created_at модели MarkCodeVerificationResponse.

        :return: created_at модели MarkCodeVerificationResponse.
        :rtype: str
        """
        return self.__created_at

    @created_at.setter
    def created_at(self, value):
        """
        Устанавливает created_at модели MarkCodeVerificationResponse.

        :param value: created_at модели MarkCodeVerificationResponse.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `created_at`, must not be `None`")  # noqa: E501
        self.__created_at = value

    @property
    def cancellation_details(self):
        """
        Возвращает cancellation_details модели MarkCodeVerificationResponse.

        :return: cancellation_details модели MarkCodeVerificationResponse.
        :rtype: MarkCodeVerificationCancellationDetails
        """
        return self.__cancellation_details

    @cancellation_details.setter
    def cancellation_details(self, value):
        """
        Устанавливает cancellation_details модели MarkCodeVerificationResponse.

        :param value: cancellation_details модели MarkCodeVerificationResponse.
        :type value: MarkCodeVerificationCancellationDetails
        """
        if value is None:
            self.__cancellation_details = None
        elif isinstance(value, dict):
            self.__cancellation_details = MarkCodeVerificationCancellationDetails(value)
        elif isinstance(value, MarkCodeVerificationCancellationDetails):
            self.__cancellation_details = value
        else:
            self.__cancellation_details = value
