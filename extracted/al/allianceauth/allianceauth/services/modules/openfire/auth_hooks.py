__lazy_modules__ = ["django.contrib.auth.models", "django.http"]

import logging
from typing import TYPE_CHECKING

from django.conf import settings
from django.template.loader import render_to_string
from django.utils.translation import gettext_lazy as _
from django.utils.html import mark_safe

from allianceauth import hooks
from allianceauth.menu.hooks import MenuItemHook
from allianceauth.services.hooks import ServicesHook, UrlHook

from .tasks import OpenfireTasks
from .manager import OpenfireManager
from . import urls

if TYPE_CHECKING:
    from django.contrib.auth.models import User
    from django.http import HttpRequest

logger = logging.getLogger(__name__)


class OpenfireService(ServicesHook):
    def __init__(self) -> None:
        ServicesHook.__init__(self)
        self.name = 'openfire'
        self.service_url = settings.JABBER_URL
        self.access_perm = 'openfire.access_openfire'
        self.name_format = '{character_name}'
        self.service_ctrl_template = 'services/openfire/openfire_service_ctrl.html'

    @property
    def title(self) -> str:
        return _("Jabber")

    def delete_user(self, user: "User", notify_user: bool = False) -> bool:
        logger.debug(f'Deleting user {user} {self.name} account')
        return OpenfireTasks.delete_user(user, notify_user=notify_user)

    def validate_user(self, user: "User") -> None:
        logger.debug(f'Validating user {user} {self.name} account')
        if OpenfireTasks.has_account(user) and not self.service_active_for_user(user):
            self.delete_user(user, notify_user=True)

    def update_groups(self, user: "User") -> None:
        logger.debug(f'Updating {self.name} groups for {user}')
        if OpenfireTasks.has_account(user):
            OpenfireTasks.update_groups.delay(user.pk)

    def update_all_groups(self) -> None:
        logger.debug(f'Update all {self.name} groups called')
        OpenfireTasks.update_all_groups.delay()

    def service_active_for_user(self, user: "User") -> bool:
        return user.has_perm(self.access_perm)

    def render_services_ctrl(self, request: "HttpRequest") -> str:
        """
        Example for rendering the service control panel row
        You can override the default template and create a
        custom one if you wish.
        :param request:
        :return:
        """
        urls = self.Urls()
        urls.auth_activate = 'openfire:activate'
        urls.auth_deactivate = 'openfire:deactivate'
        urls.auth_set_password = 'openfire:set_password'
        urls.auth_reset_password = 'openfire:reset_password'
        return render_to_string(self.service_ctrl_template, {
            'service_name': self.title,
            'urls': urls,
            'service_url': self.service_url,
            'username': OpenfireManager.add_address_to_username(request.user.openfire.username) if OpenfireTasks.has_account(request.user) else ''
        }, request=request)


@hooks.register('url_hook')
def register_urls() -> UrlHook:
    return UrlHook(urls, namespace='openfire', base_url=r'^openfire/', excluded_views=['allianceauth.services.modules.openfire.views.webhook'])


@hooks.register('services_hook')
def register_service() -> OpenfireService:
    return OpenfireService()
