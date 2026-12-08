# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.receipt_data.mark_code_verification_mode import MarkCodeVerificationMode


class MarkCodeVerificationOptions(BaseObject):
    """
    Настройки проверки кодов маркировки в [разрешительном режиме](/developers/payment-acceptance/receipts/54fz/other-services/marking#permissive-mode).
    Обязательный параметр, если вы используете онлайн-кассу АТОЛ Онлайн, LIFE PAY, RocketR с подключенной
    проверкой кодов маркировки (модулем ТС ПИоТ), даже если в чеке нет маркированных товаров.
    """  # noqa: E501

    __mode = None

    @property
    def mode(self):
        """
        Возвращает mode модели MarkCodeVerificationOptions.

        :return: mode модели MarkCodeVerificationOptions.
        :rtype: MarkCodeVerificationMode
        """
        return self.__mode

    @mode.setter
    def mode(self, value):
        """
        Устанавливает mode модели MarkCodeVerificationOptions.

        :param value: mode модели MarkCodeVerificationOptions.
        :type value: MarkCodeVerificationMode
        """
        if value is None:
            raise ValueError("Invalid value for `mode`, must not be `None`")
        value = str(value)
        if value not in {getattr(MarkCodeVerificationMode, _n) for _n in dir(MarkCodeVerificationMode)
                         if not _n.startswith('_') and _n != 'UNKNOWN'}:  # noqa: E501
            raise ValueError("Invalid value for `mode`: " + value)
        self.__mode = value
