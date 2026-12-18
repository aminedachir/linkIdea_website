"""Flask CLI commands (run with FLASK_APP=run.py)."""
import click
from flask import Flask

from .services.categories import seed_categories


def register_cli(app: Flask) -> None:
    @app.cli.command("seed-categories")
    def seed_categories_command():
        """Create the default project categories that do not exist yet (idempotent)."""
        created, skipped = seed_categories()
        click.echo(f"Categories: {created} created, {skipped} already present.")
