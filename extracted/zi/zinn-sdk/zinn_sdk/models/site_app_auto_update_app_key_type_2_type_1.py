from enum import StrEnum


class SiteAppAutoUpdateAppKeyType2Type1(StrEnum):
    ABANTECART = "abantecart"
    CONCRETECMS = "concretecms"
    CRAFT = "craft"
    DOLIBARR = "dolibarr"
    DRUPAL = "drupal"
    JOOMLA = "joomla"
    MAGENTO = "magento"
    MATOMO = "matomo"
    MAUTIC = "mautic"
    MEDIAWIKI = "mediawiki"
    MODX = "modx"
    NEXTCLOUD = "nextcloud"
    OPENCART = "opencart"
    OSCOMMERCE = "oscommerce"
    OSTICKET = "osticket"
    OWNCLOUD = "owncloud"
    PAYLOAD = "payload"
    PHPBB = "phpbb"
    PIWIGO = "piwigo"
    PRESTASHOP = "prestashop"
    SILVERSTRIPE = "silverstripe"
    STRAPI = "strapi"
    SUITECRM = "suitecrm"
    TYPO3 = "typo3"
    WOOCOMMERCE = "woocommerce"
    WORDPRESS = "wordpress"
    ZENPHOTO = "zenphoto"

    def __str__(self) -> str:
        return str(self.value)
