"""Auth commands — login, logout, whoami."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._config import (
    clear_oauth_tokens,
    get_api_key,
    get_base_url,
    get_bearer_token,
    get_config,
    remove_config,
    save_oauth_tokens,
    set_config,
)
from cekura.cli._output import console, print_error, print_success

app = typer.Typer(help="Authentication management.")


@app.command()
def login(
    api_key: Optional[str] = typer.Option(
        None, "--api-key", "-k",
        help="Set an API key directly (skips browser login).",
    ),
) -> None:
    """Authenticate with Cekura.

    By default opens a browser to complete login via OAuth.
    Pass --api-key to store a key directly instead.
    """
    if api_key:
        set_config("api_key", api_key)
        print_success("API key saved to ~/.cekura/config.toml")
        return

    from cekura.cli._oauth import OAuthError, run_oauth_flow

    api_url = get_base_url()
    console.print(f"Opening browser to log in at [bold]{api_url}[/bold] ...")
    console.print("[dim]Waiting for browser login (timeout: 5 min). Press Ctrl+C to cancel.[/dim]")

    try:
        token_data = run_oauth_flow(api_url)
    except KeyboardInterrupt:
        print_error("Login cancelled.")
        raise SystemExit(2)
    except TimeoutError as e:
        print_error(str(e))
        raise SystemExit(2)
    except OAuthError as e:
        print_error(f"Login failed: {e}")
        raise SystemExit(2)

    save_oauth_tokens(
        access_token=token_data["access_token"],
        refresh_token=token_data["refresh_token"],
        expires_in=token_data.get("expires_in", 3600),
    )
    print_success("Logged in successfully. Credentials saved to ~/.cekura/config.toml")

    # Auto-detect and save default organization/project so list commands work without --project-id
    try:
        from cekura import Cekura
        client = Cekura(bearer_token=token_data["access_token"], base_url=api_url, client_source="cli")
        orgs_resp = client._http.request("GET", "/user/organizations/")
        orgs = orgs_resp.get("results", orgs_resp) if isinstance(orgs_resp, dict) else orgs_resp
        if orgs:
            org = orgs[0] if isinstance(orgs, list) else orgs
            org_id = org.get("id")
            if org_id:
                set_config("default_organization_id", str(org_id))
                console.print(f"[dim]Default organization: {org.get('name', org_id)} (id={org_id})[/dim]")

                # Try to get a default project too
                projs_resp = client._http.request("GET", "/user/v1/projects", params={"organization_id": org_id})
                projs = projs_resp.get("results", projs_resp) if isinstance(projs_resp, dict) else projs_resp
                if projs:
                    proj = projs[0] if isinstance(projs, list) else projs
                    proj_id = proj.get("id")
                    if proj_id:
                        set_config("default_project_id", str(proj_id))
                        console.print(f"[dim]Default project: {proj.get('name', proj_id)} (id={proj_id})[/dim]")
    except Exception as e:
        # Non-fatal — surface in dim text so user knows defaults weren't saved
        console.print(f"[dim yellow]Could not auto-detect defaults: {e}[/dim yellow]")
        console.print("[dim]Set them manually: cekura config set default_project_id N[/dim]")


@app.command()
def logout() -> None:
    """Remove all stored credentials (OAuth tokens and API key)."""
    clear_oauth_tokens()
    remove_config("api_key")
    remove_config("default_organization_id")
    remove_config("default_project_id")
    print_success("Logged out. All credentials removed.")


@app.command()
def whoami() -> None:
    """Show current authentication status."""
    api_url = get_base_url()

    # OAuth session
    bearer = get_bearer_token(api_url=api_url)
    if bearer:
        config = get_config()
        expires_at = config.get("token_expires_at", "unknown")
        console.print("[bold]Auth method:[/bold] OAuth (browser login)")
        console.print(f"[bold]Token expires:[/bold] {expires_at}")
        console.print(f"[bold]API URL:[/bold] {api_url}")
        return

    # API key
    api_key = get_api_key()
    if api_key:
        masked = api_key[:4] + "..." + api_key[-4:] if len(api_key) > 8 else "****"
        console.print("[bold]Auth method:[/bold] API key")
        console.print(f"[bold]API Key:[/bold] {masked}")
        console.print(f"[bold]API URL:[/bold] {api_url}")
        return

    print_error("Not authenticated. Run 'cekura auth login' or set CEKURA_API_KEY.")
    raise SystemExit(2)
