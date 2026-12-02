import json
import re
from contextlib import contextmanager

import typer

from asndb.asndb import ASNDB

app = typer.Typer()

asn_regex = re.compile(r"^(?:AS)?(\d+)$", re.IGNORECASE)


@contextmanager
def asndb_cli_context():
    client = ASNDB()
    try:
        yield client
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from e


@app.command(help="Lookup ASN by IP address")
def ip(
    ip_or_asn: str = typer.Argument(..., help="IP address to lookup"),
    include_subnets: bool = typer.Option(False, "--include-subnets", "-s", help="Include subnets in the response"),
):
    with asndb_cli_context() as client:
        asn = client.lookup_ip_sync(ip_or_asn, include_subnets=include_subnets)
        print(json.dumps(asn, indent=2))


@app.command(help="Lookup ASN by AS number")
def asn(
    asn: str = typer.Argument(..., help="AS number to lookup"),
    include_subnets: bool = typer.Option(False, "--include-subnets", "-s", help="Include subnets in the response"),
):
    as_number = int(asn_regex.match(asn).group(1))
    with asndb_cli_context() as client:
        asn = client.lookup_asn_sync(as_number, include_subnets=include_subnets)
        print(json.dumps(asn, indent=2))


@app.command(help="Get all the ASNs for an organization, by its registered organization ID, e.g. GOGL-ARIN")
def org(
    org: str = typer.Argument(..., help="Organization to lookup, e.g. GOGL-ARIN or CLOUD14-ARIN"),
    include_subnets: bool = typer.Option(False, "--include-subnets", "-s", help="Include subnets in the response"),
):
    with asndb_cli_context() as client:
        org = client.lookup_org_sync(org, include_subnets=include_subnets)
        print(json.dumps(org, indent=2))


@app.command(help="Search for ASNs by name or description")
def search(
    query: str = typer.Argument(..., help="Search term"),
):
    with asndb_cli_context() as client:
        results = client.search_sync(query)
        print(json.dumps(results, indent=2))


def main():
    app()


if __name__ == "__main__":
    main()
