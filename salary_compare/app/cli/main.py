"""
CLI entry point.

Defines the root ``salary`` command group and wires up sub-commands.
Run via: ``python -m app.cli.main`` or ``salary`` (after install).
"""

from __future__ import annotations

import logging
import sys

import click

from app.cli.commands.compare import compare
from app.cli.commands.negotiate import negotiate

# Configure root logger — CLI users see INFO and above.
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)


@click.group(
    name="salary",
    help=(
        "Salary Offer Comparison & Negotiation Calculator\n\n"
        "Compare multiple job offers using REAL take-home income after Thai PIT,\n"
        "Social Security, and Provident Fund deductions."
    ),
)
@click.version_option(version="0.1.0", prog_name="salary")
@click.option(
    "--debug/--no-debug",
    default=False,
    help="Enable DEBUG logging.",
    is_eager=True,
)
def cli(debug: bool) -> None:
    """Root CLI group."""
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)


cli.add_command(compare)
cli.add_command(negotiate)


if __name__ == "__main__":
    cli()
