from django.contrib import admin
from django.shortcuts import reverse
from ...admin import ServicesUserAdmin
from .models import OpenfireUser, UserMessageWebhook, RoomMessageWebhook, GroupMessageWebhook, SystemMessageWebhook, OpenfireWebhook
from .manager import api, OpenfireManager
from django.conf import settings
from django import forms
from django.utils.html import mark_safe


@admin.register(OpenfireUser)
class OpenfireUserAdmin(ServicesUserAdmin):
    list_display = ServicesUserAdmin.list_display + ('username',)
    search_fields = ServicesUserAdmin.search_fields + ('username', )


def webhook_url(uuid):
    return settings.SITE_URL + reverse('openfire:webhook', kwargs={'uuid': uuid})


class WebhookUrlWidget(forms.Widget):
    def render(self, name, value, attrs=None, renderer=None):
        url = ''
        if value:
            url = webhook_url(value)
        return mark_safe(f"<input id='id_uuid' name='uuid' type='hidden' value={value or ''}><a href='{url}'>{url}</a>")


class OpenfireWebhookForm(forms.ModelForm):
    uuid = forms.UUIDField(widget=WebhookUrlWidget, label='Webhook URL')


class OpenfireWebhookAdmin(admin.ModelAdmin):
    list_display = ('uuid', 'description')
    form = OpenfireWebhookForm
    actions = ['test_message']

    def webhook_url(self, webhook):
        if webhook and webhook.uuid:
            return webhook_url(webhook.uuid)
        return ''

    def get_changeform_initial_data(self, request):
        return {'uuid': OpenfireWebhook._meta.get_field('uuid').get_default()}

    @admin.action(description='Send a test message')
    def test_message(self, request, queryset):
        for wh in queryset:
            wh.send_message("Test webhook message.")
        self.message_user(request, f"Sent test message to {queryset.count()} webhook{'s' if queryset.count() > 1 else ''}")


@admin.register(UserMessageWebhook)
class OpenfireUserMessageWebhookAdmin(OpenfireWebhookAdmin):
    fields = ('uuid', 'description', 'username', 'discord_webhook', 'message_format')
    list_display = ('uuid', 'username', 'description')


class GroupMessageWebhookForm(forms.ModelForm):
    def clean_group_name(self):
        name = self.cleaned_data['group_name']
        return OpenfireManager._sanitize_groupname(name)


@admin.register(GroupMessageWebhook)
class OpenfireGroupMessageWebhookAdmin(OpenfireWebhookAdmin):
    fields = ('uuid', 'description', 'group_name', 'discord_webhook', 'message_format')
    list_display = ('uuid', 'group_name', 'description')
    form = GroupMessageWebhookForm


@admin.register(RoomMessageWebhook)
class OpenfireRoomMessageWebhookAdmin(OpenfireWebhookAdmin):
    fields = ('uuid', 'description', 'room_name', 'room_password', 'chat_service', 'discord_webhook', 'message_format')
    list_display = ('uuid', 'room_name', 'description')

    def get_form(self, *args, **kwargs):
        form = super().get_form(*args, **kwargs)
        form.base_fields['room_password'].widget = forms.PasswordInput(render_value=True)
        return form


@admin.register(SystemMessageWebhook)
class OpenfireSysmtemMessageWebhookAdmin(OpenfireWebhookAdmin):
    fields = ('uuid', 'description', 'discord_webhook', 'message_format')
    list_display = ('uuid', 'description')
