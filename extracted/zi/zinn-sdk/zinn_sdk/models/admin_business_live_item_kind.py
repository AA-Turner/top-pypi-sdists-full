from enum import StrEnum


class AdminBusinessLiveItemKind(StrEnum):
    CART_ABANDONED = "cart_abandoned"
    CHECKOUT_ABANDONED = "checkout_abandoned"
    MARKETPLACE_ORDER = "marketplace_order"
    ORDER = "order"
    PAYMENT_FAILED = "payment_failed"
    PLUGIN_CANCEL = "plugin_cancel"
    PLUGIN_CHECKOUT_CLICK = "plugin_checkout_click"
    PLUGIN_DOWNLOAD_CLICK = "plugin_download_click"
    PLUGIN_INSTALL = "plugin_install"
    PLUGIN_PURCHASE = "plugin_purchase"
    PLUGIN_REFUND = "plugin_refund"
    PLUGIN_RENEWAL = "plugin_renewal"
    PLUGIN_TRIAL = "plugin_trial"
    REFUND = "refund"
    RENEWAL = "renewal"
    SIGNUP = "signup"
    TICKET = "ticket"
    TRIAL_ACTIVATED = "trial_activated"
    TRIAL_CONVERTED = "trial_converted"
    TRIAL_ENDED = "trial_ended"
    TRIAL_STARTED = "trial_started"

    def __str__(self) -> str:
        return str(self.value)
