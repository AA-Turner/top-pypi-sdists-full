# -*- coding: utf-8 -*-
from yookassa.domain.common.response_object import ResponseObject
from yookassa.domain.response.pos_link_response import PosLinkResponse


class PosLinkListResponse(ResponseObject):
    """
    Список кассовых ссылок. Если результатов больше, чем задано в `limit`, список будет выводиться
    фрагментами. В этом случае в ответе на запрос вернется фрагмент списка и параметр `next_cursor`
    с указателем на следующий фрагмент.
    """  # noqa: E501

    __type = None
    """Формат выдачи результатов запроса. Возможное значение: ~`list` (список)."""  # noqa: E501

    __items = None
    """Массив кассовых ссылок."""  # noqa: E501

    __next_cursor = None
    """Указатель на следующий фрагмент списка. Обязательный параметр, если размер списка больше размера выдачи (`limit`) и конец выдачи не достигнут."""  # noqa: E501

    @property
    def type(self):
        """
        Возвращает type модели PosLinkListResponse.

        :return: type модели PosLinkListResponse.
        :rtype: str
        """
        return self.__type

    @type.setter
    def type(self, value):
        """
        Устанавливает type модели PosLinkListResponse.

        :param value: type модели PosLinkListResponse.
        :type value: str
        """
        self.__type = value

    @property
    def items(self):
        """
        Возвращает items модели PosLinkListResponse.

        :return: items модели PosLinkListResponse.
        :rtype: list[PosLinkResponse]
        """
        return self.__items

    @items.setter
    def items(self, value):
        """
        Устанавливает items модели PosLinkListResponse.

        :param value: items модели PosLinkListResponse.
        :type value: list[PosLinkResponse]
        """
        if isinstance(value, list):
            self.__items = [PosLinkResponse(item) for item in value]
        else:
            self.__items = value

    @property
    def next_cursor(self):
        """
        Возвращает next_cursor модели PosLinkListResponse.

        :return: next_cursor модели PosLinkListResponse.
        :rtype: str
        """
        return self.__next_cursor

    @next_cursor.setter
    def next_cursor(self, value):
        """
        Устанавливает next_cursor модели PosLinkListResponse.

        :param value: next_cursor модели PosLinkListResponse.
        :type value: str
        """
        self.__next_cursor = value
