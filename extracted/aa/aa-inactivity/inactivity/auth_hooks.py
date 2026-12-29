"""Alliance Auth hooks for Inactivity."""

from django.utils.translation import gettext_lazy as _

from allianceauth import hooks
from allianceauth.services.hooks import MenuItemHook, UrlHook

from inactivity import urls
from inactivity.models import LeaveOfAbsence


class LeaveOfAbsenceMenuItem(MenuItemHook):
    """Menu item with a count of open requests."""

    def __init__(self):
        """Set the name, icon and URL of the menu item."""
        MenuItemHook.__init__(
            self,
            _("Leave of Absence"),
            "fas fa-business-time fa-fw",
            "inactivity:index",
            navactive=["inactivity:"],
        )

    def render(self, request):
        """Render the menu item for users with access."""
        if request.user.has_perm("inactivity.manage_leave"):
            app_count = LeaveOfAbsence.objects.unapproved_count()
            self.count = app_count if app_count and app_count > 0 else None
        if request.user.has_perm("inactivity.basic_access"):
            return MenuItemHook.render(self, request)
        return ""


@hooks.register("menu_item_hook")
def register_menu():
    """Register the menu item."""
    return LeaveOfAbsenceMenuItem()


@hooks.register("url_hook")
def register_urls():
    """Register the URLs of Inactivity."""
    return UrlHook(urls, "inactivity", r"^inactivity/")
