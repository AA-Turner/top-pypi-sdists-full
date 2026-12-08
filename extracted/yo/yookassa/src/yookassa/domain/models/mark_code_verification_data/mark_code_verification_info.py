# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject


class MarkCodeVerificationInfo(BaseObject):
    """
    Код маркировки товара.

    Проверить можно только код маркировки в формате GS1.M (тег в 54 ФЗ — 1305).
    """  # noqa: E501

    __gs_1m = None
    """Код товара в формате GS1.M (тег в 54 ФЗ — 1305). Для всех онлайн-касс, кроме LIFE PAY, рекомендуется закодировать код в Base64."""  # noqa: E501

    @property
    def gs_1m(self):
        """
        Возвращает gs_1m модели MarkCodeVerificationInfo.

        :return: gs_1m модели MarkCodeVerificationInfo.
        :rtype: str
        """
        return self.__gs_1m

    @gs_1m.setter
    def gs_1m(self, value):
        """
        Устанавливает gs_1m модели MarkCodeVerificationInfo.

        :param value: gs_1m модели MarkCodeVerificationInfo.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `gs_1m`, must not be `None`")  # noqa: E501
        value = str(value)
        if len(value) < 1:
            raise ValueError("Invalid value for `gs_1m`, length must be greater than or equal to `1`")  # noqa: E501
        if len(value) > 200:
            raise ValueError("Invalid value for `gs_1m`, length must be less than or equal to `200`")  # noqa: E501
        self.__gs_1m = value
