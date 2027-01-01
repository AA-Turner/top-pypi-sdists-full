"""Register local lifecycle and execution without duplicating shared commands."""
import typer

from . import configuration, queries, runtime, settings, submission


def register(parent):
    from cosmosforge.client import cli
    app = typer.Typer(no_args_is_help=True, help='Run and inspect reviews on this machine using Docker.')

    @app.callback()
    def local(ctx: typer.Context):
        token = settings.active.set(True)
        ctx.call_on_close(lambda: settings.active.reset(token))

    for name in ('init', 'up', 'down', 'doctor', 'logs'):
        app.command(name)(getattr(runtime, name))
    app.command('config')(configuration.configure)
    app.command('review')(submission.review)
    app.command('tbs-analyze')(submission.tbs_analyze)
    app.command('runs')(queries.runs)
    app.command('status')(queries.status)
    for name in ('results', 'artifacts', 'artifact', 'cancel'):
        app.command(name)(getattr(cli, name))
    credentials = typer.Typer(help='Manage local model credentials.')
    credentials.command('set')(runtime.credentials)
    app.add_typer(credentials, name='credentials')
    parent.add_typer(app, name='local')
