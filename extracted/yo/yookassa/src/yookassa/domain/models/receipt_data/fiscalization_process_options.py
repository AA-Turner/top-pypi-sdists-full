# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.receipt_data.mark_code_verification_options import MarkCodeVerificationOptions


class FiscalizationProcessOptions(BaseObject):
    """
    Параметры для управления фискализацией чека.
    """  # noqa: E501

    __mark_code_verification_options = None

    @property
    def mark_code_verification_options(self):
        """
        Возвращает mark_code_verification_options модели FiscalizationProcessOptions.

        :return: mark_code_verification_options модели FiscalizationProcessOptions.
        :rtype: MarkCodeVerificationOptions
        """
        return self.__mark_code_verification_options

    @mark_code_verification_options.setter
    def mark_code_verification_options(self, value):
        """
        Устанавливает mark_code_verification_options модели FiscalizationProcessOptions.

        :param value: mark_code_verification_options модели FiscalizationProcessOptions.
        :type value: MarkCodeVerificationOptions
        """
        if isinstance(value, dict) and value:
            options = MarkCodeVerificationOptions(value)
            if options.mode is None:
                raise ValueError('mode not specified in mark_code_verification_options')
            self.__mark_code_verification_options = options
        elif not value:
            self.__mark_code_verification_options = None
        elif isinstance(value, MarkCodeVerificationOptions):
            if value.mode is None:
                raise ValueError('mode not specified in mark_code_verification_options')
            self.__mark_code_verification_options = value
        else:
            raise TypeError('Invalid mark_code_verification_options data type')
