# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.mark_code_verification_data.mark_code_blocking_authority import MarkCodeBlockingAuthority
from yookassa.domain.models.mark_code_verification_data.mark_code_blocking_details_status import \
    MarkCodeBlockingDetailsStatus


class MarkCodeBlockingDetails(BaseObject):
    """
    Информация о блокировке розничной продажи товара.
    """  # noqa: E501

    __status = None
    """Наличие блокировки розничной продажи товара."""  # noqa: E501

    __authorities = None
    """Органы власти, которые установили блокировку розничной продажи товара."""  # noqa: E501

    @property
    def status(self):
        """
        Возвращает status модели MarkCodeBlockingDetails.

        :return: status модели MarkCodeBlockingDetails.
        :rtype: str
        """
        return self.__status

    @status.setter
    def status(self, value):
        """
        Устанавливает status модели MarkCodeBlockingDetails.

        :param value: status модели MarkCodeBlockingDetails.
        :type value: str
        """
        if value is None:
            self.__status = None
        else:
            value = str(value)
            if value not in {getattr(MarkCodeBlockingDetailsStatus, _n) for _n in dir(MarkCodeBlockingDetailsStatus) if not _n.startswith('_')}:  # noqa: E501
                value = MarkCodeBlockingDetailsStatus.UNKNOWN
            self.__status = value

    @property
    def authorities(self):
        """
        Возвращает authorities модели MarkCodeBlockingDetails.

        :return: authorities модели MarkCodeBlockingDetails.
        :rtype: list[str]
        """
        return self.__authorities

    @authorities.setter
    def authorities(self, value):
        """
        Устанавливает authorities модели MarkCodeBlockingDetails.

        :param value: authorities модели MarkCodeBlockingDetails.
        :type value: list[str]
        """
        if value is None:
            self.__authorities = None
        elif isinstance(value, list):
            valid_values = {getattr(MarkCodeBlockingAuthority, _n) for _n in dir(MarkCodeBlockingAuthority) if not _n.startswith('_')}  # noqa: E501
            self.__authorities = [
                item if item in valid_values else MarkCodeBlockingAuthority.UNKNOWN
                for item in value
            ]
        else:
            self.__authorities = value
