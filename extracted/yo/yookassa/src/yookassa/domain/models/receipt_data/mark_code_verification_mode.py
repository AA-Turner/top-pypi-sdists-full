# -*- coding: utf-8 -*-

class MarkCodeVerificationMode:
    """
    Способ проверки кодов маркировки в разрешительном режиме.
    [Перечень возможных значений](/developers/payment-acceptance/receipts/54fz/other-services/parameters-values#mark-code-verification-mode)
    """  # noqa: E501

    """
    Список допустимых значений
    """
    VERIFICATION_AT_FISCALIZATION = 'verification_at_fiscalization'
    """Проверка кодов маркировки при фискализации чека"""

    PRELIMINARY_VERIFICATION = 'preliminary_verification'
    """Предварительная проверка кодов маркировки"""

    NO_VERIFICATION = 'no_verification'
    """Проверка кодов маркировки не выполняется"""

    UNKNOWN = 'unknown'
    """Неизвестное значение."""
