"""Cekura CLI — testing and observability for voice AI agents."""

from __future__ import annotations

import typer

from cekura.cli.commands import (
    agents,
    alerts,
    api_keys,
    auth,
    billing,
    calls,
    config,
    critical_metric_scenarios,
    cron,
    dashboards,
    deep_research_insights,
    metric_failure_mode_insights,
    metric_reviews,
    metrics,
    organizations,
    personalities,
    phone_numbers,
    predefined_metrics,
    projects,
    results,
    run,
    runs,
    scenario_improvement_sessions,
    scenarios,
    slack,
    test_profiles,
    test_sets,
)

app = typer.Typer(
    name="cekura",
    help="Cekura CLI — testing and observability for voice AI agents.",
    no_args_is_help=True,
    epilog="Tip: Use --format json for machine-readable output.",
)

app.add_typer(auth.app, name="auth")
app.add_typer(agents.app, name="agents")
app.add_typer(scenarios.app, name="scenarios")
app.add_typer(metrics.app, name="metrics")
app.add_typer(run.app, name="run")
app.add_typer(runs.app, name="runs")
app.add_typer(results.app, name="results")
app.add_typer(calls.app, name="calls")
app.add_typer(alerts.app, name="alerts")
app.add_typer(projects.app, name="projects")
app.add_typer(personalities.app, name="personalities")
app.add_typer(test_profiles.app, name="test-profiles")
app.add_typer(cron.app, name="cron")
app.add_typer(config.app, name="config")
app.add_typer(dashboards.app, name="dashboards")
app.add_typer(metric_reviews.app, name="metric-reviews")
app.add_typer(critical_metric_scenarios.app, name="critical-metric-scenarios")
app.add_typer(test_sets.app, name="test-sets")
app.add_typer(predefined_metrics.app, name="predefined-metrics")
app.add_typer(scenario_improvement_sessions.app, name="scenario-improvement-sessions")
app.add_typer(metric_failure_mode_insights.app, name="insights")
app.add_typer(deep_research_insights.app, name="deep-research")
app.add_typer(slack.app, name="slack")
app.add_typer(phone_numbers.app, name="phone-numbers")
app.add_typer(billing.app, name="billing")
app.add_typer(organizations.app, name="organizations")
app.add_typer(api_keys.app, name="api-keys")


@app.command("version")
def version() -> None:
    """Show the Cekura SDK version."""
    from cekura import __version__

    typer.echo(f"cekura {__version__}")


if __name__ == "__main__":
    app()
