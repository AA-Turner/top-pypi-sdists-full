# -*- coding: utf-8 -*-
import uuid

from yookassa.client import ApiClient
from yookassa.domain.common.http_verb import HttpVerb
from yookassa.domain.request import MarkCodeVerificationRequest
from yookassa.domain.response import MarkCodeVerificationResponse


class MarkCodeVerification:
    """
    Класс, представляющий модель MarkCodeVerification.
    """  # noqa: E501

    base_path = '/mark_code_verifications'

    def __init__(self):
        self.client = ApiClient()

    @classmethod
    def create(cls, params, idempotency_key=None):
        """
        Создание проверки кодов маркировки

        :param params: Данные передаваемые в API
        :param idempotency_key: Ключ идемпотентности
        :return: MarkCodeVerificationResponse Объект ответа, возвращаемого API при создании проверки кодов маркировки
        """
        instance = cls()
        path = cls.base_path

        if not idempotency_key:
            idempotency_key = uuid.uuid4()

        headers = {
            'Idempotence-Key': str(idempotency_key)
        }

        if isinstance(params, dict):
            params_object = MarkCodeVerificationRequest(params)
        elif isinstance(params, MarkCodeVerificationRequest):
            params_object = params
        else:
            raise TypeError('Invalid params value type')

        response = instance.client.request(HttpVerb.POST, path, None, headers, params_object)
        return MarkCodeVerificationResponse(response)
