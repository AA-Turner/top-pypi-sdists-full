from unittest import TestCase
from unittest.mock import patch

import montecarlodata.settings as settings
from montecarlodata.tools import AdvancedOptions, prompt_for_hidden_values

# Six names, so an unsorted set is very unlikely to come out in order by chance.
_UNORDERED = ["zulu", "alpha", "mike_x", "bravo", "yankee", "charlie"]


class AdvancedOptionsHelpTest(TestCase):
    # The help text must not depend on set order, which changes between Python processes, or
    # every `--help`, clidocs build and generated reference shows the names in a new order.

    def test_mutually_exclusive_names_are_sorted(self):
        option = AdvancedOptions(["--foo"], help="Foo.", mutually_exclusive_options=_UNORDERED)
        self.assertEqual(
            option.help,
            "Foo. This option cannot be used with "
            "'alpha', 'bravo', 'charlie', 'mike-x', 'yankee', and 'zulu'.",
        )

    def test_required_names_are_sorted(self):
        option = AdvancedOptions(["--foo"], help="Foo.", required_with_options=_UNORDERED)
        self.assertEqual(
            option.help,
            "Foo. This option requires setting "
            "'alpha', 'bravo', 'charlie', 'mike-x', 'yankee', and 'zulu'.",
        )

    def test_values_with_required_options_are_sorted(self):
        option = AdvancedOptions(
            ["--foo"],
            help="Foo.",
            required_options_for_values=["bar"],
            values_with_required_options=_UNORDERED,
        )
        self.assertEqual(
            option.help,
            "Foo. This option requires setting 'bar' when it is set to one of these values: "
            "alpha, bravo, charlie, mike_x, yankee, zulu.",
        )


class PromptForHiddenValuesTest(TestCase):
    @patch("montecarlodata.tools.click.prompt")
    def test_single_sentinel_value_is_prompted(self, prompt_mock):
        prompt_mock.return_value = "entered-secret"

        result = prompt_for_hidden_values(
            {"databricks_client_secret": settings.SHOW_PROMPT_VALUE, "user": "Apollo"}
        )

        self.assertEqual(result, {"databricks_client_secret": "entered-secret", "user": "Apollo"})
        prompt_mock.assert_called_once_with("databricks_client_secret", hide_input=True)

    @patch("montecarlodata.tools.click.prompt")
    def test_multiple_sentinel_values_each_prompted(self, prompt_mock):
        prompt_mock.side_effect = ["secret-a", "secret-b"]

        result = prompt_for_hidden_values(
            {
                "databricks_client_secret": settings.SHOW_PROMPT_VALUE,
                "databricks_client_id": "public-id",
                "token": settings.SHOW_PROMPT_VALUE,
            }
        )

        self.assertEqual(
            result,
            {
                "databricks_client_secret": "secret-a",
                "databricks_client_id": "public-id",
                "token": "secret-b",
            },
        )
        self.assertEqual(prompt_mock.call_count, 2)

    @patch("montecarlodata.tools.click.prompt")
    def test_non_sentinel_values_pass_through_untouched(self, prompt_mock):
        changes = {"user": "Apollo", "host": "example.com"}

        result = prompt_for_hidden_values(changes)

        self.assertEqual(result, changes)
        prompt_mock.assert_not_called()

    @patch("montecarlodata.tools.click.prompt")
    def test_value_containing_but_not_equal_to_sentinel_is_untouched(self, prompt_mock):
        # Only an exact "-1" match should prompt — substrings must not.
        changes = {"password": "-1234", "note": "value -1 here"}

        result = prompt_for_hidden_values(changes)

        self.assertEqual(result, changes)
        prompt_mock.assert_not_called()

    @patch("montecarlodata.tools.click.prompt")
    def test_empty_dict_prompts_nothing(self, prompt_mock):
        result = prompt_for_hidden_values({})

        self.assertEqual(result, {})
        prompt_mock.assert_not_called()

    @patch("montecarlodata.tools.click.prompt")
    def test_none_passes_through(self, prompt_mock):
        result = prompt_for_hidden_values(None)

        self.assertIsNone(result)
        prompt_mock.assert_not_called()
