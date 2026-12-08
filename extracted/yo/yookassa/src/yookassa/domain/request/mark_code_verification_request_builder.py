# -*- coding: utf-8 -*-
from yookassa.domain.models.mark_code_verification_data.request.mark_code_verification_request_item import \
    MarkCodeVerificationRequestItem
from yookassa.domain.request.mark_code_verification_request import MarkCodeVerificationRequest


class MarkCodeVerificationRequestBuilder(object):
    """
    Конструктор запроса на создание проверки кодов маркировки.
    """  # noqa: E501

    def __init__(self):
        self.__request = MarkCodeVerificationRequest()

    def set_items(self, value):
        """
        Устанавливает items модели MarkCodeVerificationRequestBuilder.

        :param value: items модели MarkCodeVerificationRequestBuilder.
        :type value: list[MarkCodeVerificationRequestItem]
        :rtype: MarkCodeVerificationRequestBuilder
        """
        self.__request.items = value
        return self

    def add_item(self, value):
        """
        Добавляет товар в items модели MarkCodeVerificationRequestBuilder.

        :param value: товар для проверки кодов маркировки.
        :type value: MarkCodeVerificationRequestItem
        :rtype: MarkCodeVerificationRequestBuilder
        """
        if isinstance(value, dict):
            value = MarkCodeVerificationRequestItem(value)
        if not isinstance(value, MarkCodeVerificationRequestItem):
            raise TypeError('Invalid item type in MarkCodeVerificationRequestBuilder.items')
        items = list(self.__request.items) if self.__request.items else []
        items.append(value)
        self.__request.items = items
        return self

    def build(self):
        """
        Возвращает request модели MarkCodeVerificationRequestBuilder.

        :return: request модели MarkCodeVerificationRequestBuilder.
        :rtype: MarkCodeVerificationRequest
        """
        return self.__request
