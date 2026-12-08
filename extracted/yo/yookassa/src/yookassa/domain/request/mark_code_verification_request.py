# -*- coding: utf-8 -*-
from yookassa.domain.common import RequestObject
from yookassa.domain.models.mark_code_verification_data.request.mark_code_verification_request_item import \
    MarkCodeVerificationRequestItem


class MarkCodeVerificationRequest(RequestObject):
    """
    Данные для создания проверки кодов маркировки.
    """  # noqa: E501

    __items = None
    """Список товаров, для которых нужно проверить коды маркировки в разрешительном режиме. Не более 100 товаров."""  # noqa: E501

    @property
    def items(self):
        """
        Возвращает items модели MarkCodeVerificationRequest.

        :return: items модели MarkCodeVerificationRequest.
        :rtype: list[MarkCodeVerificationRequestItem]
        """
        return self.__items

    @items.setter
    def items(self, value):
        """
        Устанавливает items модели MarkCodeVerificationRequest.

        :param value: items модели MarkCodeVerificationRequest.
        :type value: list[MarkCodeVerificationRequestItem]
        """
        if value is None:
            raise ValueError("Invalid value for `items`, must not be `None`")  # noqa: E501
        if not isinstance(value, list):
            raise TypeError('Invalid items value type')
        items = []
        for item in value:
            if isinstance(item, dict):
                items.append(MarkCodeVerificationRequestItem(item))
            elif isinstance(item, MarkCodeVerificationRequestItem):
                items.append(item)
            else:
                raise TypeError('Invalid item type in MarkCodeVerificationRequest.items')
        self.__items = items

    def validate(self):
        """
        Валидация данных модели MarkCodeVerificationRequest.
        """
        if not self.has_items():
            self.__set_validation_error('MarkCodeVerificationRequest.items not specified')

        if len(self.items) > 100:
            self.__set_validation_error('MarkCodeVerificationRequest.items must contain no more than 100 items')

        for item in self.items:
            if item.mark_code_info is None:
                self.__set_validation_error('mark_code_info not specified in MarkCodeVerificationRequest.items')
            if item.mark_code_info.gs_1m is None:
                self.__set_validation_error('gs_1m not specified in MarkCodeVerificationRequest.items.mark_code_info')

    def has_items(self):
        """
        Проверяет, были ли установлены товары для проверки кодов маркировки.

        :rtype: bool
        """
        return bool(self.items) and bool(len(self.items))

    def __set_validation_error(self, message):
        """
        Устанавливает message в Exception при валидации модели MarkCodeVerificationRequest.

        :param message: message модели Exception.
        :type message: str
        """
        raise ValueError(message)
