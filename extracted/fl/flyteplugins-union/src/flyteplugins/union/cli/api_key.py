import rich_click as click
from flyte.cli import _common as common
from rich.markup import escape
from rich.panel import Panel


@click.command("api-key")
@click.option("--name", type=str, help="Name for API key", required=True)
@click.option(
    "--no-default-policies",
    "skip_default_policy_assignments",
    is_flag=True,
    help="Skip attaching the server's default policies. Grant access explicitly via 'flyte create assignment'.",
)
@click.pass_obj
def create_api_key(cfg: common.CLIConfig, name: str, skip_default_policy_assignments: bool):
    """
    Create an API key for headless authentication.

    This creates OAuth application credentials that can be used to authenticate
    with Union without interactive login. The generated API key should be set
    as the FLYTE_API_KEY environment variable. Oauth applications should not be
    confused with Union Apps, which are a different construct entirely.

    Examples:

        # Create an API key named "ci-pipeline"
        $ flyte create api-key --name ci-pipeline

        # Create a locked-down key with no default policy attachments
        $ flyte create api-key --name ci-pipeline --no-default-policies

        # The output will include an export command like:
        # export FLYTE_API_KEY="<base64-encoded-credentials>"
    """
    from flyteplugins.union.remote import ApiKey

    # Api keys (aka oauth apps) are not scoped to project/domain.
    cfg.init(project="", domain="")

    try:
        api_key = ApiKey.create(name=name, skip_default_policy_assignments=skip_default_policy_assignments)

        console = common.get_console()

        # Create formatted output with panel
        output = (
            f"[green bold]Name:[/green bold] {api_key.display_name}\n"
            f"[green bold]Client ID:[/green bold] {api_key.client_id}\n\n"
            f"[yellow bold]⚠️  The following API key will only be shown once. Be sure to keep it safe![/yellow bold]\n\n"
            f"Configure your headless CLI by setting the following environment variable:\n\n"
            f'[cyan]export FLYTE_API_KEY="{api_key.encoded_credentials}"[/cyan]'
        )

        console.print(
            Panel.fit(
                output,
                title="[bold]API Key Created Successfully[/bold]",
                border_style="green",
            )
        )

    except Exception as e:
        raise click.ClickException(f"Unable to create api-key with name: {name}\n{e}") from e


@click.command("api-key")
@click.argument("client-id", type=str, required=False)
@click.option("--limit", type=int, default=100, help="Maximum number of keys to list")
@click.pass_obj
def get_api_key(cfg: common.CLIConfig, client_id: str | None, limit: int):
    """
    Get or list API keys.

    If CLIENT-ID is provided, gets a specific API key. CLIENT-ID can be the key's
    client ID or, on organizations using the Zitadel identity provider, its name.
    Otherwise, lists all API keys with their names and client IDs.

    Examples:

        # List all API keys
        $ flyte get api-key

        # List with a limit
        $ flyte get api-key --limit 10

        # Get a specific API key
        $ flyte get api-key my-client-id

        # Get a specific API key by name
        $ flyte get api-key ci-pipeline
    """
    from flyteplugins.union.remote import ApiKey

    # Api keys (aka oauth apps) are not scoped to project/domain.
    cfg.init(project="", domain="")

    console = common.get_console()

    try:
        if client_id:
            # Get specific key
            key = ApiKey.get(client_id=client_id)
            console.print(common.format(f"API Key {key.display_name}", [key], "json"))
        else:
            # List all keys
            keys = list(ApiKey.listall(limit=limit))
            if not keys:
                console.print("[yellow]No API keys found.[/yellow]")
                return

            console.print(common.format("API Keys", keys, cfg.output_format))

    except Exception as e:
        raise click.ClickException(f"Unable to get api-key(s): {e}") from e


@click.command("api-key")
@click.argument("client-id", type=str)
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def delete_api_key(cfg: common.CLIConfig, client_id: str, yes: bool):
    """
    Delete an API key.

    CLIENT-ID can be the key's client ID or, on organizations using the Zitadel
    identity provider, its name.

    Examples:

        # Delete an API key (with confirmation)
        $ flyte delete api-key my-client-id

        # Delete without confirmation
        $ flyte delete api-key my-client-id --yes
    """
    from flyteplugins.union.remote import ApiKey

    # Api keys (aka oauth apps) are not scoped to project/domain.
    cfg.init(project="", domain="")

    console = common.get_console()

    # Look the key up first, so the prompt and the result name it, and a client ID that matches no
    # key is reported rather than "deleted" (the Zitadel backend deletes a missing key without error).
    try:
        key = ApiKey.get(client_id=client_id)
    except Exception as e:
        raise click.ClickException(f"Unable to find api-key {client_id}: {e}") from e
    label = f"'{key.display_name}' (client ID {key.client_id})"

    if not yes:
        click.confirm(f"Are you sure you want to delete API key {label}?", abort=True)

    try:
        ApiKey.delete(client_id=key.client_id)
        console.print(f"[green]✓[/green] Successfully deleted API key: [cyan]{label}[/cyan]")

    except Exception as e:
        raise click.ClickException(f"Unable to delete api-key: {e}") from e


@click.command("api-key")
@click.argument("client-id", type=str)
@click.option(
    "--rotate-secret",
    is_flag=True,
    help="Issue a new secret and retire the current one.",
)
@click.option("--yes", is_flag=True, help="Skip confirmation prompt")
@click.pass_obj
def update_api_key(cfg: common.CLIConfig, client_id: str, rotate_secret: bool, yes: bool):
    """
    Update an API key.

    With --rotate-secret, issues a new secret for the key and prints a new
    FLYTE_API_KEY. The client ID, name and policy assignments stay the same.
    Update every place that uses the old secret. An old secret used in the
    last 10 minutes can keep working for up to 10 minutes after rotation.

    Only keys on Zitadel can be rotated. CLIENT-ID can be the key's client ID
    or its name.

    Examples:

        # Rotate the secret of an API key (with confirmation)
        $ flyte update api-key ci-pipeline --rotate-secret

        # Rotate without confirmation
        $ flyte update api-key ci-pipeline --rotate-secret --yes
    """
    from flyteplugins.union.remote import ApiKey

    if not rotate_secret:
        raise click.UsageError("Nothing to update. Pass --rotate-secret to issue a new secret.")

    # Api keys (aka oauth apps) are not scoped to project/domain.
    cfg.init(project="", domain="")

    try:
        key = ApiKey.get(client_id=client_id)
    except Exception as e:
        raise click.ClickException(f"Unable to find api-key {client_id}: {e}") from e
    label = f"'{key.display_name}' (client ID {key.client_id})"

    if not yes:
        click.confirm(
            f"Rotate the secret of API key {label}? Update every place that uses the current secret.",
            abort=True,
        )

    try:
        rotated = ApiKey.rotate(client_id=key.client_id)
    except Exception as e:
        raise click.ClickException(f"Unable to rotate api-key {label}: {e}") from e

    # Escape server-provided values: a key name with Rich markup (e.g. "[/]") would
    # otherwise raise MarkupError here, after rotation succeeded, and hide the new key.
    output = (
        f"[green bold]Name:[/green bold] {escape(rotated.display_name)}\n"
        f"[green bold]Client ID:[/green bold] {escape(rotated.client_id)}\n\n"
        f"[yellow bold]⚠️  The following API key will only be shown once. Be sure to keep it safe![/yellow bold]\n"
        "[yellow]Update every place that uses the previous secret. If it was used in the last\n"
        "10 minutes, it can keep working for up to 10 minutes.[/yellow]\n\n"
        f"Configure your headless CLI by setting the following environment variable:\n\n"
        f'[cyan]export FLYTE_API_KEY="{rotated.encoded_credentials}"[/cyan]'
    )
    common.get_console().print(Panel.fit(output, title="[bold]API Key Secret Rotated[/bold]", border_style="green"))
