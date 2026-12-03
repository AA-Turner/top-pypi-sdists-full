from unittest import mock

from django import urls
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.test import RequestFactory, TestCase
from django.http import HttpResponseBadRequest, HttpResponseNotAllowed
from django.contrib.admin import AdminSite

from allianceauth.authentication.models import Permission, User
from allianceauth.groupmanagement.models import Group, ReservedGroupName
from allianceauth.tests.auth_utils import AuthUtils

from .auth_hooks import OpenfireService
from .models import OpenfireUser, OpenfireWebhook, GroupMessageWebhook, RoomMessageWebhook, SystemMessageWebhook, \
    UserMessageWebhook, strip_markdown_formatting, parse_discord_timestamp, parse_timestamps
from .tasks import OpenfireTasks
from .manager import OpenfireManager, PingBotException
from .admin import OpenfireWebhookAdmin

MODULE_PATH = 'allianceauth.services.modules.openfire'
DEFAULT_AUTH_GROUP = 'Member'


def add_permissions():
    permission = Permission.objects.get(codename='access_openfire')
    members = Group.objects.get_or_create(name=DEFAULT_AUTH_GROUP)[0]
    AuthUtils.add_permissions_to_groups([permission], [members])


class OpenfireHooksTestCase(TestCase):
    def setUp(self):
        self.member = 'member_user'
        member = AuthUtils.create_member(self.member)
        OpenfireUser.objects.create(user=member, username=self.member)
        self.none_user = 'none_user'
        AuthUtils.create_user(self.none_user)
        self.service = OpenfireService
        add_permissions()

    def test_has_account(self):
        member = User.objects.get(username=self.member)
        none_user = User.objects.get(username=self.none_user)
        self.assertTrue(OpenfireTasks.has_account(member))
        self.assertFalse(OpenfireTasks.has_account(none_user))

    def test_service_enabled(self):
        service = self.service()
        member = User.objects.get(username=self.member)
        none_user = User.objects.get(username=self.none_user)

        self.assertTrue(service.service_active_for_user(member))
        self.assertFalse(service.service_active_for_user(none_user))

    @mock.patch(MODULE_PATH + '.tasks.OpenfireManager')
    def test_update_all_groups(self, manager):
        service = self.service()
        service.update_all_groups()
        # Check member and blue user have groups updated
        self.assertTrue(manager.update_user_groups.called)
        self.assertEqual(manager.update_user_groups.call_count, 1)

    def test_update_groups(self):
        # Check member has Member group updated
        with mock.patch(MODULE_PATH + '.tasks.OpenfireManager') as manager:
            service = self.service()
            member = User.objects.get(username=self.member)
            service.update_groups(member)
            self.assertTrue(manager.update_user_groups.called)
            args, kwargs = manager.update_user_groups.call_args
            user_id, groups = args
            self.assertIn(DEFAULT_AUTH_GROUP, groups)
            self.assertEqual(user_id, member.openfire.username)

        # Check none user does not have groups updated
        with mock.patch(MODULE_PATH + '.tasks.OpenfireManager') as manager:
            service = self.service()
            none_user = User.objects.get(username=self.none_user)
            service.update_groups(none_user)
            self.assertFalse(manager.update_user_groups.called)

    @mock.patch(MODULE_PATH + '.tasks.OpenfireManager')
    def test_validate_user(self, manager):
        service = self.service()
        # Test member is not deleted
        member = User.objects.get(username=self.member)
        service.validate_user(member)
        self.assertTrue(member.openfire)

        # Test none user is deleted
        none_user = User.objects.get(username=self.none_user)
        OpenfireUser.objects.create(user=none_user, username='abc123')
        service.validate_user(none_user)
        self.assertTrue(manager.delete_user.called)
        with self.assertRaises(ObjectDoesNotExist):
            _ = User.objects.get(username=self.none_user).openfire

    @mock.patch(MODULE_PATH + '.tasks.OpenfireManager')
    def test_delete_user(self, manager):
        member = User.objects.get(username=self.member)

        service = self.service()
        result = service.delete_user(member)

        self.assertTrue(result)
        self.assertTrue(manager.delete_user.called)
        with self.assertRaises(ObjectDoesNotExist):
            _ = User.objects.get(username=self.member).openfire

    def test_render_services_ctrl(self):
        service = self.service()
        member = User.objects.get(username=self.member)
        request = RequestFactory().get('/services/')
        request.user = member

        response = service.render_services_ctrl(request)
        self.assertTemplateUsed(service.service_ctrl_template)
        self.assertIn(urls.reverse('openfire:deactivate'), response)
        self.assertIn(urls.reverse('openfire:reset_password'), response)
        self.assertIn(urls.reverse('openfire:set_password'), response)

        # Test register becomes available
        member.openfire.delete()
        member = User.objects.get(username=self.member)
        request.user = member
        response = service.render_services_ctrl(request)
        self.assertIn(urls.reverse('openfire:activate'), response)


class OpenfireViewsTestCase(TestCase):
    def setUp(self):
        self.member = AuthUtils.create_member('auth_member')
        self.member.email = 'auth_member@example.com'
        self.member.save()
        AuthUtils.add_main_character(self.member, 'auth_member', '12345', corp_id='111', corp_name='Test Corporation')
        add_permissions()

    def login(self):
        self.client.force_login(self.member)

    @mock.patch(MODULE_PATH + '.tasks.OpenfireManager')
    @mock.patch(MODULE_PATH + '.views.OpenfireManager.add_user')
    def test_activate(self, add_user, tasks_manager):
        self.login()
        expected_username = 'auth_member'
        add_user.return_value = (expected_username, 'abc123')

        response = self.client.get(urls.reverse('openfire:activate'))

        self.assertTrue(add_user.called)
        self.assertTrue(tasks_manager.update_user_groups.called)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed('services/service_credentials.html')
        self.assertContains(response, expected_username)
        openfire_user = OpenfireUser.objects.get(user=self.member)
        self.assertEqual(openfire_user.username, expected_username)

    @mock.patch(MODULE_PATH + '.tasks.OpenfireManager')
    def test_deactivate(self, manager):
        self.login()
        OpenfireUser.objects.create(user=self.member, username='some member')

        response = self.client.get(urls.reverse('openfire:deactivate'))

        self.assertTrue(manager.delete_user.called)
        self.assertRedirects(response, expected_url=urls.reverse('services:services'), target_status_code=200)
        with self.assertRaises(ObjectDoesNotExist):
            _ = User.objects.get(pk=self.member.pk).openfire

    @mock.patch(MODULE_PATH + '.views.OpenfireManager')
    def test_set_password(self, manager):
        self.login()
        OpenfireUser.objects.create(user=self.member, username='some member')

        response = self.client.post(urls.reverse('openfire:set_password'), data={'password': '1234asdf'})

        self.assertTrue(manager.update_user_pass.called)
        args, kwargs = manager.update_user_pass.call_args
        self.assertEqual(kwargs['password'], '1234asdf')
        self.assertRedirects(response, expected_url=urls.reverse('services:services'), target_status_code=200)

    @mock.patch(MODULE_PATH + '.views.OpenfireManager.update_user_pass')
    def test_reset_password(self, update_pass):
        self.login()
        OpenfireUser.objects.create(user=self.member, username='some member')

        update_pass.return_value = 'hunter2'

        response = self.client.get(urls.reverse('openfire:reset_password'))

        self.assertTemplateUsed(response, 'services/service_credentials.html')
        self.assertContains(response, 'some member')
        self.assertContains(response, 'hunter2')


class OpenfireManagerTestCase(TestCase):
    def setUp(self):
        self.manager = OpenfireManager

    def test__sanitize_username(self):
        test_username = " My_Test User\"'&/:<>@name\\20name"

        result_username = self.manager._OpenfireManager__sanitize_username(test_username)

        self.assertEqual(result_username, 'My_Test\\20User\\22\\27\\26\\2f\\3a\\3c\\3e\\40name\\5c20name')

    def test__sanitize_groupname(self):
        test_groupname = " My_Test Groupname"

        result_groupname = self.manager._sanitize_groupname(test_groupname)

        self.assertEqual(result_groupname, "my_testgroupname")

    def test_add_address_to_username(self):
        self.assertEqual(self.manager.add_address_to_username('testuser', prefix=None), 'testuser@' + settings.JABBER_SERVER)

    def test_add_address_to_username_prefix(self):
        self.assertEqual(self.manager.add_address_to_username('testuser', prefix='prefix'), 'testuser@prefix.' + settings.JABBER_SERVER)

    @mock.patch(MODULE_PATH + '.manager.OpenfireManager._ensure_server_groups_exist')
    @mock.patch(MODULE_PATH + '.manager.api.users')
    def test_update_user_groups(self, api, _):
        groups = ["AddGroup", "othergroup", "Guest Group"]
        server_groups = ["othergroup", "Guest Group", "REMOVE group"]
        username = "testuser"
        api.get_user_groups.return_value = server_groups

        self.manager.update_user_groups(username, groups)

        self.assertTrue(api.add_user_groups.called)
        args, kwargs = api.add_user_groups.call_args
        self.assertEqual(args[1], ["addgroup"])

        self.assertTrue(api.remove_user_groups.called)
        args, kwargs = api.remove_user_groups.call_args
        self.assertEqual(args[1], ["removegroup"])

    @mock.patch(MODULE_PATH + '.manager.OpenfireManager._ensure_server_groups_exist')
    @mock.patch(MODULE_PATH + '.manager.api.users')
    def test_update_user_groups_not_add_reserved(self, api, _):
        ReservedGroupName.objects.create(name='Reserved')
        groups = ["AddGroup", "Reserved"]
        username = "testuser"
        api.get_user_groups.return_value = []

        self.manager.update_user_groups(username, groups)

        self.assertTrue(api.add_user_groups.called)
        args, kwargs = api.add_user_groups.call_args
        self.assertIn("addgroup", args[1])
        self.assertNotIn("reserved", args[1])

    @mock.patch(MODULE_PATH + '.manager.OpenfireManager._ensure_server_groups_exist')
    @mock.patch(MODULE_PATH + '.manager.api.users')
    def test_update_user_groups_not_remove_reserved(self, api, _):
        ReservedGroupName.objects.create(name="Reserved")
        groups = []
        server_groups = ["remove", "reserved"]
        username = "testuser"
        api.get_user_groups.return_value = server_groups

        self.manager.update_user_groups(username, groups)

        self.assertTrue(api.remove_user_groups.called)
        args, kwargs = api.remove_user_groups.call_args
        self.assertIn("remove", args[1])
        self.assertNotIn("reserved", args[1])

    @mock.patch(MODULE_PATH + '.manager.api.groups')
    def test_ensure_groups_exist(self, api):
        groups = ["nicename", "uG!y n#M*"]
        api.get_groups.return_value = {'nicename': {}}

        self.manager._ensure_server_groups_exist(groups)

        self.assertEqual(api.add_group.call_count, 1)

        name = api.add_group.call_args.args[0]
        desc = api.add_group.call_args.args[1]
        self.assertEqual(name, self.manager._sanitize_groupname(groups[1]))
        self.assertEqual(desc, groups[1])

    @mock.patch(MODULE_PATH + '.manager.api.messages.send_broadcast')
    def test_send_system_message(self, mock_api):
        self.manager.send_system_message('test')
        self.assertTrue(mock_api.called)
        self.assertEqual(mock_api.call_args.args[0], 'test')

    @mock.patch(MODULE_PATH + '.manager.logger.debug')
    @mock.patch(MODULE_PATH + '.manager.PingBot')
    def test_send_user_message(self, bot, logger):
        bot.return_value.connect.return_value = True
        bot.return_value.message_sent = True
        self.manager.send_user_message('testuser', 'hello world')
        self.assertTrue(bot.called)
        username, password, to_address, message = bot.call_args.args
        self.assertEqual(username, self.manager.add_address_to_username(settings.BROADCAST_USER))
        self.assertEqual(password, settings.BROADCAST_USER_PASSWORD)
        self.assertEqual(to_address, self.manager.add_address_to_username('testuser'))
        self.assertEqual(message, 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('testuser', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.logger.error')
    @mock.patch(MODULE_PATH + '.manager.PingBot')
    def test_send_user_message_not_sent(self, bot, logger):
        bot.return_value.connect.return_value = True
        bot.return_value.message_sent = False
        with self.assertRaises(PingBotException):
            self.manager.send_user_message('testuser', 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('Failed', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.logger.error')
    @mock.patch(MODULE_PATH + '.manager.PingBot')
    def test_send_user_message_no_connection(self, bot, logger):
        bot.return_value.connect.return_value = False
        with self.assertRaises(PingBotException):
            self.manager.send_user_message('testuser', 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('Unable', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.OpenfireManager._ensure_server_groups_exist')
    @mock.patch(MODULE_PATH + '.manager.logger.debug')
    @mock.patch(MODULE_PATH + '.manager.PingBot')
    def test_send_group_message(self, bot, logger, _):
        bot.return_value.connect.return_value = True
        bot.return_value.message_sent = True
        self.manager.send_group_message('testgroup', 'hello world')
        self.assertTrue(bot.called)
        username, password, to_address, message = bot.call_args.args
        self.assertEqual(username, self.manager.add_address_to_username(settings.BROADCAST_USER))
        self.assertEqual(password, settings.BROADCAST_USER_PASSWORD)
        self.assertEqual(to_address, self.manager.add_address_to_username('testgroup', prefix=settings.BROADCAST_SERVICE_NAME))
        self.assertEqual(message, 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('testgroup', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.OpenfireManager._ensure_server_groups_exist')
    @mock.patch(MODULE_PATH + '.manager.logger.error')
    @mock.patch(MODULE_PATH + '.manager.PingBot')
    def test_send_group_message_not_sent(self, bot, logger, _):
        bot.return_value.connect.return_value = True
        bot.return_value.message_sent = False
        with self.assertRaises(PingBotException):
            self.manager.send_group_message('testgroup', 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('Failed', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.OpenfireManager._ensure_server_groups_exist')
    @mock.patch(MODULE_PATH + '.manager.logger.error')
    @mock.patch(MODULE_PATH + '.manager.PingBot')
    def test_send_group_message_no_connection(self, bot, logger, _):
        bot.return_value.connect.return_value = False
        with self.assertRaises(PingBotException):
            self.manager.send_group_message('testgroup', 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('Unable', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.logger.debug')
    @mock.patch(MODULE_PATH + '.manager.RoomBot')
    @mock.patch(MODULE_PATH + '.manager.api.rooms.grant_user_role')
    def test_send_room_message(self, api, bot, logger):
        bot.return_value.connect.return_value = True
        bot.return_value.message_sent = True
        self.manager.send_room_message('testroom', 'hello world', room_password='testpassword', chatservice='testchatservice')
        self.assertTrue(api.called)
        self.assertTupleEqual(api.call_args.args, ('testroom', settings.BROADCAST_USER, 'members'))
        self.assertEqual(api.call_args.kwargs['servicename'], 'testchatservice')
        self.assertTrue(bot.called)
        username, password, room_address, nickname, message = bot.call_args.args
        room_password = bot.call_args.kwargs['room_password']
        self.assertEqual(username, self.manager.add_address_to_username(settings.BROADCAST_USER))
        self.assertEqual(password, settings.BROADCAST_USER_PASSWORD)
        self.assertEqual(room_address, self.manager.add_address_to_username('testroom', prefix='testchatservice'))
        self.assertEqual(room_password, 'testpassword')
        self.assertEqual(message, 'hello world')
        self.assertEqual(nickname, settings.BROADCAST_USER)
        self.assertTrue(logger.called)
        self.assertIn('testroom', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.logger.error')
    @mock.patch(MODULE_PATH + '.manager.RoomBot')
    @mock.patch(MODULE_PATH + '.manager.api.rooms.grant_user_role')
    def test_send_room_message_not_sent(self, api, bot, logger):
        bot.return_value.connect.return_value = True
        bot.return_value.message_sent = False
        with self.assertRaises(PingBotException):
            self.manager.send_room_message('testroom', 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('Failed', logger.call_args.args[0])

    @mock.patch(MODULE_PATH + '.manager.logger.error')
    @mock.patch(MODULE_PATH + '.manager.RoomBot')
    @mock.patch(MODULE_PATH + '.manager.api.rooms.grant_user_role')
    def test_send_room_message_no_connection(self, api, bot, logger):
        bot.return_value.connect.return_value = False
        with self.assertRaises(PingBotException):
            self.manager.send_room_message('testroom', 'hello world')
        self.assertTrue(logger.called)
        self.assertIn('Unable', logger.call_args.args[0])


class BaseWebhook(OpenfireWebhook):
    pass  # need to not be abstract: meta isn't inherited


class WebhookTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.group_name = 'test group'
        cls.discord_payload = {
            'content': 'test ping please ignore',
            'embeds': [
                {
                    'title': 'test embed',
                    'description': 'this is an embed',
                    'footer': {'text': 'this is a footer'},
                    'url': 'http://localhost'
                }
            ]
        }
        cls.text_payload = 'test ping please ignore'
        cls.markdown_text = '**BOLD**'
        cls.timestamp = '<t:1791323940:d>'

    def test_strip_markdown(self):
        output = strip_markdown_formatting(self.markdown_text)
        self.assertEqual(output, 'BOLD')

    def test_parse_timestamp(self):
        output = parse_timestamps(self.timestamp)
        self.assertEqual(output, '10/06/26')

    def test_parse_all_timestamps(self):
        input = 'KEEP <t:1791323940:t> THIS <t:1791323940:d> TEXT'
        output = parse_timestamps(input)
        self.assertEqual(output, 'KEEP 9:59 PM THIS 10/06/26 TEXT')

    @mock.patch(MODULE_PATH + '.models.naturaltime')
    def test_parse_timestamp_formats(self, naturaltime):
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 't')), '9:59 PM')
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 'T')), '9:59:00 PM')
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 'd')), '10/06/26')
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 'D')), 'October 06, 2026')
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 'f')), 'October 06, 2026 at 9:59 PM')
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 'F')), 'Tuesday, October 06, 2026 at 9:59 PM')
        naturaltime.return_value = 'in 1 hour'
        self.assertEqual(parse_discord_timestamp(self.timestamp.replace('d', 'R')), 'in 1 hour')
        self.assertTrue(naturaltime.called)

    @mock.patch(MODULE_PATH + '.models.OpenfireWebhook._format_discord_payload')
    @mock.patch(MODULE_PATH + '.models.OpenfireWebhook._format_payload')
    def test_choose_discord_format(self, payload, discord_payload):
        webhook = BaseWebhook(discord_webhook=True)
        webhook.process_payload({})
        self.assertFalse(payload.called)
        self.assertTrue(discord_payload.called)

    @mock.patch(MODULE_PATH + '.models.OpenfireWebhook._format_discord_payload')
    @mock.patch(MODULE_PATH + '.models.OpenfireWebhook._format_payload')
    def test_choose_not_discord_format(self, payload, discord_payload):
        webhook = BaseWebhook(discord_webhook=False, message_format='not blank')
        webhook.process_payload({})
        self.assertTrue(payload.called)
        self.assertFalse(discord_payload.called)

    @mock.patch(MODULE_PATH + '.models.OpenfireWebhook._format_discord_payload')
    @mock.patch(MODULE_PATH + '.models.OpenfireWebhook._format_payload')
    def test_choose_no_format(self, payload, discord_payload):
        webhook = BaseWebhook(discord_webhook=False, message_format='')
        webhook.process_payload({})
        self.assertFalse(payload.called)
        self.assertFalse(discord_payload.called)

    def test_format_discord_payload(self):
        webhook = BaseWebhook(discord_webhook=True)
        output = webhook._format_discord_payload(self.discord_payload)
        expected = '\n'.join([
            self.discord_payload['content'],
            self.discord_payload['embeds'][0]['title'],
            self.discord_payload['embeds'][0]['description'],
            self.discord_payload['embeds'][0]['footer']['text'],
            self.discord_payload['embeds'][0]['url']
        ])
        self.assertEqual(output, expected)

    def test_format_non_discord_payload(self):
        webhook = BaseWebhook(discord_webhook=False, message_format='{content}')
        output = webhook.process_payload(self.discord_payload)
        self.assertEqual(output, self.discord_payload['content'])

    @mock.patch(MODULE_PATH + '.models.eval')
    def test_custom_formatting_kwargs(self, mock_eval):
        webhook = BaseWebhook(discord_webhook=False, message_format='{content}')
        webhook.process_payload({'test_key': 'test_value'})
        self.assertIn('strip_markdown', mock_eval.call_args.args[1])
        self.assertIn('parse_timestamp', mock_eval.call_args.args[1])
        self.assertIn('test_key', mock_eval.call_args.args[1])

    @mock.patch(MODULE_PATH + '.models.GroupMessageWebhook._format_payload')
    @mock.patch(MODULE_PATH + '.models.OpenfireManager')
    def test_group_webhook_adds_group_name(self, manager, format):
        webhook = GroupMessageWebhook(group_name=self.group_name, discord_webhook=False, message_format='not blank')
        webhook.process_message({})
        self.assertTrue(format.called)
        self.assertIn('group_name', format.call_args.kwargs)

    @mock.patch(MODULE_PATH + '.models.RoomMessageWebhook._format_payload')
    @mock.patch(MODULE_PATH + '.models.OpenfireManager')
    def test_room_webhook_adds_room_name(self, manager, format):
        webhook = RoomMessageWebhook(room_name='testroom', discord_webhook=False, message_format='not blank')
        webhook.process_message({})
        self.assertTrue(format.called)
        self.assertIn('room_name', format.call_args.kwargs)

    @mock.patch(MODULE_PATH + '.models.UserMessageWebhook._format_payload')
    @mock.patch(MODULE_PATH + '.models.OpenfireManager')
    def test_user_webhook_adds_user_name(self, manager, format):
        webhook = UserMessageWebhook(username='testuser', discord_webhook=False, message_format='not blank')
        webhook.process_message({})
        self.assertTrue(format.called)
        self.assertIn('username', format.call_args.kwargs)

    @mock.patch(MODULE_PATH + '.views.UserMessageWebhook.process_message')
    def test_finds_user_webhook(self, process_message):
        webhook = UserMessageWebhook.objects.create(username='test')
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.post(url, {'a': 'b'}, content_type='application/json')
        self.assertTrue(process_message.called)

    @mock.patch(MODULE_PATH + '.views.GroupMessageWebhook.process_message')
    def test_finds_group_webhook(self, process_message):
        webhook = GroupMessageWebhook.objects.create(group_name=self.group_name)
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.post(url, {'a': 'b'}, content_type='application/json')
        self.assertTrue(process_message.called)

    @mock.patch(MODULE_PATH + '.views.RoomMessageWebhook.process_message')
    def test_finds_room_webhook(self, process_message):
        webhook = RoomMessageWebhook.objects.create(room_name='test room')
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.post(url, {'a': 'b'}, content_type='application/json')
        self.assertTrue(process_message.called)

    @mock.patch(MODULE_PATH + '.views.SystemMessageWebhook.process_message')
    def test_finds_system_webhook(self, process_message):
        webhook = SystemMessageWebhook.objects.create()
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.post(url, {'a': 'b'}, content_type='application/json')
        self.assertTrue(process_message.called)

    def test_404_no_webhook(self):
        webhook = BaseWebhook()
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.post(url, {'a': 'b'}, content_type='application/json')
        self.assertEqual(r.status_code, 404)

    def test_bad_payload_body(self):
        webhook = SystemMessageWebhook.objects.create(discord_webhook=True)
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.post(url, 'not a dict', content_type='application/json')
        self.assertIsInstance(r, HttpResponseBadRequest)

    def test_bad_webhook_method(self):
        webhook = BaseWebhook()
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        r = self.client.get(url)
        self.assertIsInstance(r, HttpResponseNotAllowed)

    @mock.patch(MODULE_PATH + '.views.SystemMessageWebhook.process_message')
    def test_non_dict_payload(self, process_message):
        webhook = SystemMessageWebhook.objects.create(discord_webhook=False, message_format='')
        url = urls.reverse('openfire:webhook', args=[webhook.uuid])
        self.client.post(url, 'not a dict', content_type='application/json')
        self.assertTrue(process_message.called)


class MockSuperUser:
    def has_perm(self, perm, obj=None):
        return True
    is_superuser = True
    is_authenticated = True


class OpenfireAdminTestCase(TestCase):
    def setUp(self):
        self.request = mock.Mock()
        self.request.user = MockSuperUser()
        self.webhook = SystemMessageWebhook.objects.create()
        self.modeladmin = OpenfireWebhookAdmin(SystemMessageWebhook, AdminSite())

    @mock.patch(MODULE_PATH + '.models.OpenfireManager.send_system_message')
    @mock.patch(MODULE_PATH + '.admin.OpenfireWebhookAdmin.message_user')
    def test_send_test_webhook_message(self, admin_message, webhook_message):
        qs = SystemMessageWebhook.objects.all()
        self.modeladmin.test_message(self.request, qs)
        self.assertTrue(webhook_message.called)
        self.assertIn('Test', webhook_message.call_args.args[0])
        self.assertTrue(admin_message.called)
        self.assertIn('1', admin_message.call_args.args[1])

    def test_webhook_url(self):
        url = self.modeladmin.webhook_url(self.webhook)
        self.assertIn(str(self.webhook.uuid), url)
        self.assertIn(settings.SITE_URL, url)

    def test_changeform_initial_data(self):
        initial = self.modeladmin.get_changeform_initial_data(self.request)
        self.assertIn('uuid', initial)
        self.assertTrue(initial['uuid'])
