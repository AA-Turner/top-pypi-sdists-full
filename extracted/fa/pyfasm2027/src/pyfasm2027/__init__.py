from pyfasmc import __version__


def main() -> None:
    from pyfasmc.cli import main as cli_main

    cli_main()


__all__ = ["__version__", "main"]
