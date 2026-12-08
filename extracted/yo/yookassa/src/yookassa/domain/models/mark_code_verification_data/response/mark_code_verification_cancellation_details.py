# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_cancellation_party_code import \
    MarkCodeVerificationCancellationPartyCode
from yookassa.domain.models.mark_code_verification_data.mark_code_verification_cancellation_reason_code import \
    MarkCodeVerificationCancellationReasonCode


class MarkCodeVerificationCancellationDetails(BaseObject):
    """
    Комментарий к статусу canceled: кто отменил проверку и по какой причине.
    """  # noqa: E501

    __party = None
    """Участник процесса проверки, который принял решение об отмене."""  # noqa: E501

    __reason = None
    """Причина отмены проверки."""  # noqa: E501

    @property
    def party(self):
        """
        Возвращает party модели MarkCodeVerificationCancellationDetails.

        :return: party модели MarkCodeVerificationCancellationDetails.
        :rtype: str
        """
        return self.__party

    @party.setter
    def party(self, value):
        """
        Устанавливает party модели MarkCodeVerificationCancellationDetails.

        :param value: party модели MarkCodeVerificationCancellationDetails.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `party`, must not be `None`")  # noqa: E501
        value = str(value)
        if value not in {getattr(MarkCodeVerificationCancellationPartyCode, _n) for _n in dir(MarkCodeVerificationCancellationPartyCode) if not _n.startswith('_')}:  # noqa: E501
            value = MarkCodeVerificationCancellationPartyCode.UNKNOWN
        self.__party = value

    @property
    def reason(self):
        """
        Возвращает reason модели MarkCodeVerificationCancellationDetails.

        :return: reason модели MarkCodeVerificationCancellationDetails.
        :rtype: str
        """
        return self.__reason

    @reason.setter
    def reason(self, value):
        """
        Устанавливает reason модели MarkCodeVerificationCancellationDetails.

        :param value: reason модели MarkCodeVerificationCancellationDetails.
        :type value: str
        """
        if value is None:
            raise ValueError("Invalid value for `reason`, must not be `None`")  # noqa: E501
        value = str(value)
        if value not in {getattr(MarkCodeVerificationCancellationReasonCode, _n) for _n in dir(MarkCodeVerificationCancellationReasonCode) if not _n.startswith('_')}:  # noqa: E501
            value = MarkCodeVerificationCancellationReasonCode.UNKNOWN
        self.__reason = value
