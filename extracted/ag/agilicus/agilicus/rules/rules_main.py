import json

import click
import click_extension
import calendar
import datetime
from zoneinfo import ZoneInfo
from ..resources import resource_type_enum

from .. import context
from . import rules
from ..output.table import output_entry


@click.command(name="add-host-prefix-rule")
@click.option("--hostname", required=True)
@click.option("--name", required=True)
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--prefix", default=None)
@click.option("--purpose", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--org-id", default=None)
@click.option("--standalone-rule-policy-id", default=None)
@click.pass_context
def cli_command_add_host_prefix_rule(ctx, action, tag, **kwargs):
    output_entry(
        ctx,
        rules.add_hostprefix_rule(
            ctx, actions=action, tags=list(tag) if tag else None, **kwargs
        ),
    )


@click.command(name="add-mfa-proof-rule")
@click.option("--name", required=True)
@click.option("--max-seconds", required=True, type=int)
@click.option("--org-id", default=None)
@click.option("--purpose", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--standalone-rule-policy-id", default=None)
@click.pass_context
def cli_command_add_mfa_proof_rule(ctx, action, tag, **kwargs):
    output_entry(
        ctx,
        rules.add_mfa_proof_rule(
            ctx, actions=action, tags=list(tag) if tag else None, **kwargs
        ),
    )


@click.command(name="add-standalone-rules-from-file")
@click.option("--rule-json-file", required=True, type=click_extension.JSONFile("r"))
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_rules_from_file(ctx, rule_json_file, **kwargs):
    print(rules.add_rules(ctx, rules=rule_json_file, **kwargs))


@click.command(name="list-standalone-rules")
@click.option("--name", default=None)
@click.option("--prefix", default=None)
@click.option("--org-id", default=None)
@click.option("--page-at-id", default=None)
@click.option("--limit", type=int, default=None)
@click.option("--rule-id", default=None)
@click.option(
    "--tag", default=None, multiple=True, help="Filter rules by tag (multiple allowed)"
)
@click.option("--standalone-rule-policy-id", multiple=True, default=None)
@click.pass_context
def cli_command_list_rules(ctx, tag=None, **kwargs):
    result = rules.list_rules(ctx, tag=list(tag) if tag else None, **kwargs)
    print(rules.format_rules(ctx, result))


@click.command(name="get-standalone-rule")
@click.option("--rule-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_get_rule(ctx, **kwargs):
    output_entry(ctx, rules.get_rule(ctx, **kwargs).to_dict())


@click.command(name="delete-standalone-rule")
@click.option("--rule-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_delete_rule(ctx, **kwargs):
    rules.delete_rule(ctx, **kwargs)


@click.command(name="update-host-prefix-rule")
@click.option("--rule-id", required=True)
@click.option("--hostname", default=None)
@click.option("--name", default=None)
@click.option("--action", default=None, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--prefix", default=None)
@click.option(
    "--tag", default=None, multiple=True, help="Set tags (replaces existing tags)"
)
@click.option("--add-tag", default=None, multiple=True, help="Add tags to existing tags")
@click.option(
    "--remove-tag", default=None, multiple=True, help="Remove tags from existing tags"
)
@click.option("--clear-tags", is_flag=True, default=False, help="Clear all tags")
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_replace_host_prefix_rule(
    ctx, action, tag, add_tag, remove_tag, clear_tags, **kwargs
):
    output_entry(
        ctx,
        rules.replace_hostprefix_rule(
            ctx,
            actions=action,
            tags=list(tag) if tag else None,
            add_tags=list(add_tag) if add_tag else None,
            remove_tags=list(remove_tag) if remove_tag else None,
            clear_tags=clear_tags,
            **kwargs,
        ).to_dict(),
    )


@click.command(name="update-standalone-rule")
@click.option("--rule-id", required=True)
@click.option("--name", default=None)
@click.option("--action", default=None, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option(
    "--tag", default=None, multiple=True, help="Set tags (replaces existing tags)"
)
@click.option("--add-tag", default=None, multiple=True, help="Add tags to existing tags")
@click.option(
    "--remove-tag", default=None, multiple=True, help="Remove tags from existing tags"
)
@click.option("--clear-tags", is_flag=True, default=False, help="Clear all tags")
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_replace_standalone_rule(
    ctx, rule_id, action, tag, add_tag, remove_tag, clear_tags, **kwargs
):
    output_entry(
        ctx,
        rules.replace_standalone_rule(
            ctx,
            rule_id,
            actions=action,
            tags=list(tag) if tag else None,
            add_tags=list(add_tag) if add_tag else None,
            remove_tags=list(remove_tag) if remove_tag else None,
            clear_tags=clear_tags,
            **kwargs,
        ).to_dict(),
    )


@click.command(name="add-standalone-rule-tree")
@click.option("--name", required=True)
@click.option("--rule-name", default=None, multiple=True)
@click.option("--child-tree-name", default=None, multiple=True)
@click.option("--description", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule tree (multiple allowed)",
)
@click.option("--org-id", default=None)
@click.option("--scope", default=None, multiple=True)
@click.option("--standalone-rule-policy-id", default=None)
@click.pass_context
def cli_command_add_rule_tree(ctx, rule_name, child_tree_name, scope, tag, **kwargs):
    if len(rule_name) == 0 and len(child_tree_name) == 0:
        raise ValueError("must provide at least one tree-name or child-tree-name")
    output_entry(
        ctx,
        rules.add_rule_tree(
            ctx,
            rules=rule_name,
            children=child_tree_name,
            scopes=scope,
            tags=list(tag) if tag else None,
            **kwargs,
        ),
    )


@click.command(name="add-standalone-rule-trees-from-file")
@click.option("--rule-tree-json-file", required=True, type=click_extension.JSONFile("r"))
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_rule_trees_from_file(ctx, rule_tree_json_file, **kwargs):
    print(rules.add_trees(ctx, trees=rule_tree_json_file, **kwargs))


@click.command(name="list-standalone-rule-trees")
@click.option("--name", default=None)
@click.option("--org-id", default=None)
@click.option("--page-at-id", default=None)
@click.option("--limit", type=int, default=None)
@click.option("--rule-tree-id", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Filter rule trees by tag (multiple allowed)",
)
@click.option("--standalone-rule-policy-id", multiple=True, default=None)
@click.pass_context
def cli_command_list_rule_trees(ctx, tag=None, **kwargs):
    result = rules.list_rule_trees(ctx, tag=list(tag) if tag else None, **kwargs)
    print(rules.format_rule_trees(ctx, result))


@click.command(name="get-standalone-rule-tree")
@click.option("--rule-tree-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_get_rule_tree(ctx, **kwargs):
    output_entry(ctx, rules.get_rule_tree(ctx, **kwargs).to_dict())


@click.command(name="update-standalone-rule-tree")
@click.option("--rule-tree-id", required=True)
@click.option("--name", default=None)
@click.option("--rule-name", default=None, multiple=True)
@click.option("--child-tree-name", default=None, multiple=True)
@click.option("--description", default=None)
@click.option(
    "--tag", default=None, multiple=True, help="Set tags (replaces existing tags)"
)
@click.option("--add-tag", default=None, multiple=True, help="Add tags to existing tags")
@click.option(
    "--remove-tag", default=None, multiple=True, help="Remove tags from existing tags"
)
@click.option("--clear-tags", is_flag=True, default=False, help="Clear all tags")
@click.option("--org-id", default=None)
@click.option("--scope", default=None, multiple=True)
@click.option("--standalone-rule-policy-id", default=None)
@click.pass_context
def cli_command_update_rule_tree(
    ctx,
    rule_name,
    child_tree_name,
    scope,
    tag,
    add_tag,
    remove_tag,
    clear_tags,
    **kwargs,
):
    output_entry(
        ctx,
        rules.replace_rule_tree(
            ctx,
            rules=rule_name,
            children=child_tree_name,
            scopes=scope,
            tags=list(tag) if tag else None,
            add_tags=list(add_tag) if add_tag else None,
            remove_tags=list(remove_tag) if remove_tag else None,
            clear_tags=clear_tags,
            **kwargs,
        ),
    )


@click.command(name="delete-standalone-rule-tree")
@click.option("--rule-tree-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_delete_rule_tree(ctx, **kwargs):
    rules.delete_rule_tree(ctx, **kwargs)


@click.command(name="add-standalone-ruleset")
@click.option("--name", required=True)
@click.option("--tree-name", default=None, multiple=True)
@click.option("--label", default=None, multiple=True)
@click.option("--org-id", default=None)
@click.option("--scope", default=None, multiple=True)
@click.option("--default-rule-tree-name", default=None)
@click.option("--standalone-rule-policy-id", default=None)
@click.pass_context
def cli_command_add_ruleset(ctx, tree_name, label, scope, **kwargs):
    output_entry(
        ctx,
        rules.add_ruleset(ctx, trees=tree_name, labels=label, scopes=scope, **kwargs),
    )


@click.command(name="add-standalone-rulesets-from-file")
@click.option("--ruleset-json-file", required=True, type=click_extension.JSONFile("r"))
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_rulesets_from_file(ctx, ruleset_json_file, **kwargs):
    print(rules.add_rulesets(ctx, rulesets=ruleset_json_file, **kwargs))


@click.command(name="list-standalone-rulesets")
@click.option("--name", default=None)
@click.option("--org-id", default=None)
@click.option("--page-at-id", default=None)
@click.option("--limit", type=int, default=None)
@click.option("--standalone-rule-policy-id", multiple=True, default=None)
@click.pass_context
def cli_command_list_rulesets(ctx, **kwargs):
    result = rules.list_rulesets(ctx, **kwargs)
    print(rules.format_rulesets(ctx, result))


@click.command(name="get-standalone-ruleset")
@click.option("--ruleset-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_get_ruleset(ctx, **kwargs):
    output_entry(ctx, rules.get_ruleset(ctx, **kwargs).to_dict())


@click.command(name="update-standalone-ruleset")
@click.option("--ruleset-id", required=True)
@click.option("--name", default=None)
@click.option("--tree-name", default=None, multiple=True)
@click.option("--label", default=None, multiple=True)
@click.option("--org-id", default=None)
@click.option("--scope", default=None, multiple=True)
@click.option("--standalone-rule-policy-id", default=None)
@click.option("--default-rule-tree-name", default=None)
@click.option("--clear-default-rule-tree", is_flag=True, default=None)
@click.pass_context
def cli_command_update_ruleset(ctx, tree_name, label, scope, **kwargs):
    output_entry(
        ctx,
        rules.replace_ruleset(
            ctx, trees=tree_name, labels=label, scopes=scope, **kwargs
        ),
    )


@click.command(name="delete-standalone-ruleset")
@click.option("--ruleset-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_delete_ruleset(ctx, **kwargs):
    rules.delete_ruleset(ctx, **kwargs)


@click.command(name="add-standalone-ruleset-rule-tree")
@click.option("--ruleset-id", required=True)
@click.option("--rule-tree-name", required=True)
@click.option("--priority", type=int, default=0)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_ruleset_rule_tree(ctx, **kwargs):
    result = rules.put_ruleset_rule_tree(ctx, **kwargs)
    output_entry(ctx, result.to_dict())


@click.command(name="update-standalone-ruleset-rule-tree")
@click.option("--ruleset-id", required=True)
@click.option("--rule-tree-name", required=True)
@click.option("--priority", required=True, type=int)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_update_ruleset_rule_tree(ctx, **kwargs):
    result = rules.patch_ruleset_rule_tree(ctx, **kwargs)
    output_entry(ctx, result.to_dict())


@click.command(name="delete-standalone-ruleset-rule-tree")
@click.option("--ruleset-id", required=True)
@click.option("--rule-tree-name", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_delete_ruleset_rule_tree(ctx, **kwargs):
    rules.delete_ruleset_rule_tree(ctx, **kwargs)


@click.command(name="add-standalone-ruleset-label")
@click.argument("label", nargs=-1)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_host_label(ctx, label, **kwargs):
    for _label in label:
        result = rules.add_label(ctx, label=_label, **kwargs)
        output_entry(ctx, result.to_dict())


@click.command(name="list-standalone-ruleset-labels")
@click.option("--org-id", default=None)
@click.option("--page-at-name", default=None)
@click.option("--limit", type=int, default=None)
@click.pass_context
def cli_command_list_ruleset_labels(ctx, **kwargs):
    results = rules.list_labels(ctx, **kwargs)
    print(rules.format_labels(ctx, results))


@click.command(name="add-standalone-ruleset-bundle")
@click.option("--name", required=True)
@click.option("--org-id", default=None)
@click.option("--label", default=None)
@click.option("--label-org-id", default=None)
@click.option("--exclude", is_flag=True, default=None)
@click.pass_context
def cli_command_add_rulesets_bundle(ctx, **kwargs):
    result = rules.add_bundle(ctx, **kwargs)
    output_entry(ctx, result)


@click.command(name="add-standalone-ruleset-bundle-label")
@click.argument("bundle-id")
@click.argument("label")
@click.option("--label-org-id", default=None)
@click.option("--exclude", is_flag=True, default=None)
@click.option("--priority", type=int, default=0)
@click.pass_context
def cli_command_add_rulesets_bundle_label(ctx, **kwargs):
    result = rules.add_bundle_label(ctx, **kwargs)
    output_entry(ctx, result.to_dict())


@click.command(name="delete-standalone-ruleset-bundle-label")
@click.argument("bundle-id")
@click.argument("label")
@click.option("--label-org-id", default=None)
@click.pass_context
def cli_command_delete_rulesets_bundle_label(ctx, **kwargs):
    result = rules.delete_bundle_label(ctx, **kwargs)
    output_entry(ctx, result.to_dict())


@click.command(name="delete-standalone-ruleset-bundle")
@click.argument("bundle-id", nargs=-1)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_delete_rulesets_bundle(ctx, bundle_id, **kwargs):
    for _bundle_id in bundle_id:
        rules.delete_bundle(ctx, bundle_id=_bundle_id, **kwargs)


@click.command(name="list-standalone-ruleset-bundles")
@click.option("--org-id", default=None)
@click.option("--page-at-id", default=None)
@click.option("--get-rulesets", is_flag=True, default=None)
@click.option("--standalone-ruleset-bundles-etag", default=None)
@click.option("--limit", type=int, default=None)
@click.pass_context
def cli_command_list_rulesets_bundle(ctx, **kwargs):
    results = rules.list_bundles(ctx, **kwargs)
    if context.output_console(ctx):
        print(rules.format_bundles(ctx, results.standalone_ruleset_bundles))
        return
    output_entry(ctx, results.to_dict())


@click.command(name="get-standalone-ruleset-bundle")
@click.argument("bundle-id")
@click.option("--org-id", default=None)
@click.option("--get-rulesets", is_flag=True, default=None)
@click.option("--standalone-rulesets-etag", default=None)
@click.pass_context
def cli_command_get_rulesets_bundle(ctx, **kwargs):
    result = rules.get_bundle(ctx, **kwargs)
    output_entry(ctx, result.to_dict())


@click.command(name="add-standalone-rule-policy")
@click.option("--object-type", default="")
@click.option("--object-id", default="")
@click.option("--policy-class", default="")
@click.option("--policy-instance", default="")
@click.option("--description", default=None)
@click.option("--annotations-json", default=None)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_rule_policy(ctx, annotations_json, **kwargs):
    annotations = None
    if annotations_json is not None:
        annotations = json.loads(annotations_json)
    output_entry(
        ctx,
        rules.add_rule_policy(ctx, annotations=annotations, **kwargs).to_dict(),
    )


@click.command(name="list-standalone-rule-policies")
@click.option("--org-id", default=None)
@click.option("--object-type")
@click.option("--object-id")
@click.option("--page-at-id", default=None)
@click.option("--limit", type=int, default=None)
@click.option("--policy-class", multiple=True)
@click.option("--policy-instance")
@click.pass_context
def cli_command_list_rule_policies(ctx, **kwargs):
    result = rules.list_rule_policies(ctx, **kwargs)
    print(rules.format_rule_policies(ctx, result))


@click.command(name="get-standalone-rule-policy")
@click.option("--policy-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_get_rule_policy(ctx, **kwargs):
    output_entry(ctx, rules.get_rule_policy(ctx, **kwargs).to_dict())


@click.command(name="update-standalone-rule-policy")
@click.option("--policy-id", required=True)
@click.option("--object-type")
@click.option("--object-id")
@click.option("--policy-class")
@click.option("--policy-instance")
@click.option("--description", default=None)
@click.option("--annotations-json", default=None)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_update_rule_policy(ctx, annotations_json, **kwargs):
    annotations = None
    if annotations_json is not None:
        annotations = json.loads(annotations_json)
    output_entry(
        ctx,
        rules.replace_rule_policy(ctx, annotations=annotations, **kwargs).to_dict(),
    )


@click.command(name="delete-standalone-rule-policy")
@click.option("--policy-id", required=True)
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_delete_rule_policy(ctx, **kwargs):
    rules.delete_rule_policy(ctx, **kwargs)


@click.command(name="add-agilicus-default-expose-allow")
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_agilicus_default_expose_allow(ctx, **kwargs):
    rules.add_agilicus_default_expose_allow(ctx, **kwargs)


@click.command(name="add-agilicus-default-policy")
@click.option("--org-id", default=None)
@click.pass_context
def cli_command_add_agilicus_default_policy(ctx, **kwargs):
    rules.add_agilicus_default_policy(ctx, **kwargs)


@click.command(name="add-scope-condition-rule")
@click.option("--name", required=True)
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--purpose", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--org-id", default=None)
@click.option("--standalone-rule-policy-id", default=None)
@click.option("--scope", default=None, multiple=True)
@click.pass_context
def cli_command_add_scope_condition_rule(ctx, action, scope, tag, **kwargs):
    output_entry(
        ctx,
        rules.add_scope_condition_rule(
            ctx,
            actions=action,
            scopes=scope,
            tags=list(tag) if tag else None,
            **kwargs,
        ),
    )


@click.command(name="add-timeframe-condition-rule")
@click.argument("start-time", type=str)
@click.argument("end-time", type=str)
@click.option("--name", required=True)
@click.option("--timezone", default="UTC")
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--purpose", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--org-id", default=None)
@click.option("--standalone-rule-policy-id", default=None)
@click.option("--negated", type=bool, default=False)
@click.pass_context
def cli_command_add_timeframe_condition_rule(
    ctx, action, start_time, end_time, timezone, tag, **kwargs
):

    # the click DateTime does not support timezone aware strings
    def _make_date_time(date_time_str):
        result = datetime.datetime.fromisoformat(date_time_str)
        if not result.tzinfo:
            return result.replace(tzinfo=ZoneInfo(timezone))
        return result

    start_time = _make_date_time(start_time)
    end_time = _make_date_time(end_time)
    output_entry(
        ctx,
        rules.add_timeframe_condition_rule(
            ctx,
            start_time=start_time,
            end_time=end_time,
            actions=action,
            tags=list(tag) if tag else None,
            **kwargs,
        ),
    )


# add timeperiod condition rule
@click.command(name="add-timeperiod-condition-rule")
@click.option("--day", multiple=True, type=click.Choice(list(calendar.day_name)))
@click.option("--start-hour", default=None, type=int)
@click.option("--end-hour", default=None, type=int)
@click.option("--start-minute", default=None, type=int)
@click.option("--end-minute", default=None, type=int)
@click.option("--timezone", default="UTC")
@click.option("--name", required=True)
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--purpose", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--org-id", default=None)
@click.option("--negated", type=bool, default=False)
@click.option("--standalone-rule-policy-id", default=None)
@click.pass_context
def cli_command_add_timeperiod_condition_rule(ctx, action, day, tag, **kwargs):
    if not day:
        raise Exception("at least one day is required")
    output_entry(
        ctx,
        rules.add_timeperiod_condition_rule(
            ctx,
            actions=action,
            days=list(day or []),
            tags=list(tag) if tag else None,
            **kwargs,
        ),
    )


@click.command(name="add-always-match-condition-rule")
@click.option("--name", required=True)
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--purpose", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--org-id", default=None)
@click.option("--standalone-rule-policy-id", default=None)
@click.option("--condition-result", default=True)
@click.pass_context
def cli_command_add_always_match_condition_rule(ctx, action, tag, **kwargs):
    output_entry(
        ctx,
        rules.add_always_match_condition_rule(
            ctx, actions=action, tags=list(tag) if tag else None, **kwargs
        ),
    )


@click.command(name="add-has-resource-permission-condition-rule")
@click.option("--name", required=True)
@click.option("--action", required=True, multiple=True, type=click.Choice(rules.ACTIONS))
@click.option("--org-id", default=None)
@click.option("--standalone-rule-policy-id", default=None)
@click.option(
    "--tag",
    default=None,
    multiple=True,
    help="Tag to attach to the rule (multiple allowed)",
)
@click.option("--resource-type", multiple=True, type=resource_type_enum)
@click.pass_context
def cli_command_add_has_resource_permission_condition_rule(
    ctx, action, resource_type, tag, **kwargs
):
    output_entry(
        ctx,
        rules.add_has_resource_permission_condition_rule(
            ctx,
            actions=action,
            resource_types=list(resource_type) or None,
            tags=list(tag) if tag else None,
            **kwargs,
        ),
    )


all_funcs = [func for func in dir() if "cli_command_" in func]


def add_commands(cli):
    glob = globals()
    for func in all_funcs:
        cli.add_command(glob[func])
