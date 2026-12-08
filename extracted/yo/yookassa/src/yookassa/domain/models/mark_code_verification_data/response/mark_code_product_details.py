# -*- coding: utf-8 -*-
from yookassa.domain.common import BaseObject
from yookassa.domain.models.mark_code_verification_data.mark_code_gray_zone_status import MarkCodeGrayZoneStatus
from yookassa.domain.models.mark_code_verification_data.mark_code_package_type import MarkCodePackageType
from yookassa.domain.models.mark_code_verification_data.mark_code_sale_status import MarkCodeSaleStatus
from yookassa.domain.models.mark_code_verification_data.mark_code_tracking_status import MarkCodeTrackingStatus
from yookassa.domain.models.mark_code_verification_data.response.mark_code_blocking_details import \
    MarkCodeBlockingDetails


class MarkCodeProductDetails(BaseObject):
    """
    Информация о товаре по результатам проверки.
    """  # noqa: E501

    __cis = None
    """Идентификатор экземпляра товара в Честном знаке."""  # noqa: E501

    __gtin = None
    """Глобальный номер товарной продукции (GTIN)."""  # noqa: E501

    __product_groups = None
    """Идентификаторы товарных групп, к которым относится товар."""  # noqa: E501

    __expires_at = None
    """Плановые дата и время истечения срока годности товара."""  # noqa: E501

    __expired_at = None
    """Фактические дата и время истечения срока годности товара."""  # noqa: E501

    __produced_at = None
    """Дата производства товара."""  # noqa: E501

    __producer_inn = None
    """ИНН производителя товара."""  # noqa: E501

    __package_type = None
    """Вид товарной единицы по данным Честного знака."""  # noqa: E501

    __tracking_status = None
    """Статус контроля прослеживаемости товара."""  # noqa: E501

    __sale_status = None
    """Статус продажи товара по данным Честного знака."""  # noqa: E501

    __gray_zone_status = None
    """Признак принадлежности табачной продукции к серой зоне."""  # noqa: E501

    __blocking_details = None
    """Информация о блокировке розничной продажи товара."""  # noqa: E501

    @property
    def cis(self):
        """
        Возвращает cis модели MarkCodeProductDetails.

        :return: cis модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__cis

    @cis.setter
    def cis(self, value):
        """
        Устанавливает cis модели MarkCodeProductDetails.

        :param value: cis модели MarkCodeProductDetails.
        :type value: str
        """
        self.__cis = None if value is None else str(value)

    @property
    def gtin(self):
        """
        Возвращает gtin модели MarkCodeProductDetails.

        :return: gtin модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__gtin

    @gtin.setter
    def gtin(self, value):
        """
        Устанавливает gtin модели MarkCodeProductDetails.

        :param value: gtin модели MarkCodeProductDetails.
        :type value: str
        """
        self.__gtin = None if value is None else str(value)

    @property
    def product_groups(self):
        """
        Возвращает product_groups модели MarkCodeProductDetails.

        :return: product_groups модели MarkCodeProductDetails.
        :rtype: list[int]
        """
        return self.__product_groups

    @product_groups.setter
    def product_groups(self, value):
        """
        Устанавливает product_groups модели MarkCodeProductDetails.

        :param value: product_groups модели MarkCodeProductDetails.
        :type value: list[int]
        """
        self.__product_groups = value

    @property
    def expires_at(self):
        """
        Возвращает expires_at модели MarkCodeProductDetails.

        :return: expires_at модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__expires_at

    @expires_at.setter
    def expires_at(self, value):
        """
        Устанавливает expires_at модели MarkCodeProductDetails.

        :param value: expires_at модели MarkCodeProductDetails.
        :type value: str
        """
        self.__expires_at = value

    @property
    def expired_at(self):
        """
        Возвращает expired_at модели MarkCodeProductDetails.

        :return: expired_at модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__expired_at

    @expired_at.setter
    def expired_at(self, value):
        """
        Устанавливает expired_at модели MarkCodeProductDetails.

        :param value: expired_at модели MarkCodeProductDetails.
        :type value: str
        """
        self.__expired_at = value

    @property
    def produced_at(self):
        """
        Возвращает produced_at модели MarkCodeProductDetails.

        :return: produced_at модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__produced_at

    @produced_at.setter
    def produced_at(self, value):
        """
        Устанавливает produced_at модели MarkCodeProductDetails.

        :param value: produced_at модели MarkCodeProductDetails.
        :type value: str
        """
        self.__produced_at = value

    @property
    def producer_inn(self):
        """
        Возвращает producer_inn модели MarkCodeProductDetails.

        :return: producer_inn модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__producer_inn

    @producer_inn.setter
    def producer_inn(self, value):
        """
        Устанавливает producer_inn модели MarkCodeProductDetails.

        :param value: producer_inn модели MarkCodeProductDetails.
        :type value: str
        """
        self.__producer_inn = None if value is None else str(value)

    @property
    def package_type(self):
        """
        Возвращает package_type модели MarkCodeProductDetails.

        :return: package_type модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__package_type

    @package_type.setter
    def package_type(self, value):
        """
        Устанавливает package_type модели MarkCodeProductDetails.

        :param value: package_type модели MarkCodeProductDetails.
        :type value: str
        """
        if value is None:
            self.__package_type = None
        else:
            value = str(value)
            if value not in {getattr(MarkCodePackageType, _n) for _n in dir(MarkCodePackageType) if not _n.startswith('_')}:  # noqa: E501
                value = MarkCodePackageType.UNKNOWN
            self.__package_type = value

    @property
    def tracking_status(self):
        """
        Возвращает tracking_status модели MarkCodeProductDetails.

        :return: tracking_status модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__tracking_status

    @tracking_status.setter
    def tracking_status(self, value):
        """
        Устанавливает tracking_status модели MarkCodeProductDetails.

        :param value: tracking_status модели MarkCodeProductDetails.
        :type value: str
        """
        if value is None:
            self.__tracking_status = None
        else:
            value = str(value)
            if value not in {getattr(MarkCodeTrackingStatus, _n) for _n in dir(MarkCodeTrackingStatus) if not _n.startswith('_')}:  # noqa: E501
                value = MarkCodeTrackingStatus.UNKNOWN
            self.__tracking_status = value

    @property
    def sale_status(self):
        """
        Возвращает sale_status модели MarkCodeProductDetails.

        :return: sale_status модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__sale_status

    @sale_status.setter
    def sale_status(self, value):
        """
        Устанавливает sale_status модели MarkCodeProductDetails.

        :param value: sale_status модели MarkCodeProductDetails.
        :type value: str
        """
        if value is None:
            self.__sale_status = None
        else:
            value = str(value)
            if value not in {getattr(MarkCodeSaleStatus, _n) for _n in dir(MarkCodeSaleStatus) if not _n.startswith('_')}:  # noqa: E501
                value = MarkCodeSaleStatus.UNKNOWN
            self.__sale_status = value

    @property
    def gray_zone_status(self):
        """
        Возвращает gray_zone_status модели MarkCodeProductDetails.

        :return: gray_zone_status модели MarkCodeProductDetails.
        :rtype: str
        """
        return self.__gray_zone_status

    @gray_zone_status.setter
    def gray_zone_status(self, value):
        """
        Устанавливает gray_zone_status модели MarkCodeProductDetails.

        :param value: gray_zone_status модели MarkCodeProductDetails.
        :type value: str
        """
        if value is None:
            self.__gray_zone_status = None
        else:
            value = str(value)
            if value not in {getattr(MarkCodeGrayZoneStatus, _n) for _n in dir(MarkCodeGrayZoneStatus) if not _n.startswith('_')}:  # noqa: E501
                value = MarkCodeGrayZoneStatus.UNKNOWN
            self.__gray_zone_status = value

    @property
    def blocking_details(self):
        """
        Возвращает blocking_details модели MarkCodeProductDetails.

        :return: blocking_details модели MarkCodeProductDetails.
        :rtype: MarkCodeBlockingDetails
        """
        return self.__blocking_details

    @blocking_details.setter
    def blocking_details(self, value):
        """
        Устанавливает blocking_details модели MarkCodeProductDetails.

        :param value: blocking_details модели MarkCodeProductDetails.
        :type value: MarkCodeBlockingDetails
        """
        if value is None:
            self.__blocking_details = None
        elif isinstance(value, dict):
            self.__blocking_details = MarkCodeBlockingDetails(value)
        elif isinstance(value, MarkCodeBlockingDetails):
            self.__blocking_details = value
        else:
            self.__blocking_details = value
