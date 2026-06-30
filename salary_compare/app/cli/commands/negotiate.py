"""
``salary negotiate`` command.

Find the minimum salary that a target offer must reach to beat a base offer.
Accepts the same JSON offer file format as ``salary compare``.
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

import click

from app.benefits.valuator import BenefitEngine
from app.cli.prompts.offer_loader import load_offers_from_dict
from app.engines.calculation_engine import CalculationEngine
from app.engines.negotiation_engine import NegotiationEngine
from app.engines.recommendation_engine import generate_negotiation_advice
from app.engines.tax_engine import build_tax_engine
from app.exporters.console_exporter import ConsoleExporter
from app.models.deduction import DeductionInput
from app.models.negotiation import NegotiationInput
from app.models.report import ReportConfig


@click.command(name="negotiate")
@click.argument("offers_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--base",
    "base_idx",
    type=int,
    default=0,
    show_default=True,
    help="0-based index of the BASE (reference) offer in the file.",
)
@click.option(
    "--target",
    "target_idx",
    type=int,
    default=1,
    show_default=True,
    help="0-based index of the TARGET offer to find salary for.",
)
@click.option(
    "--margin",
    type=float,
    default=0.05,
    show_default=True,
    help="Recommended salary margin above minimum (0.05 = 5%).",
)
@click.option(
    "--aggressive-margin",
    type=float,
    default=0.10,
    show_default=True,
    help="Aggressive salary margin above minimum (0.10 = 10%).",
)
@click.option(
    "--pvd-rate",
    type=float,
    default=0.0,
    show_default=True,
    help="PVD contribution rate for deductions (0.0–0.15).",
)
def negotiate(
    offers_file: Path,
    base_idx: int,
    target_idx: int,
    margin: float,
    aggressive_margin: float,
    pvd_rate: float,
) -> None:
    """Find the minimum salary for TARGET offer to beat BASE offer.

    OFFERS_FILE must be a JSON array of at least 2 offer objects.
    """
    try:
        raw = json.loads(offers_file.read_text(encoding="utf-8"))
        offers = load_offers_from_dict(raw)
    except (json.JSONDecodeError, KeyError, ValueError) as exc:
        click.echo(f"[ERROR] Failed to parse offers file: {exc}", err=True)
        sys.exit(1)

    if len(offers) <= max(base_idx, target_idx):
        click.echo(
            f"[ERROR] File has only {len(offers)} offers; "
            f"indices {base_idx} and {target_idx} are out of range.",
            err=True,
        )
        sys.exit(1)

    base_offer = offers[base_idx]
    target_offer = offers[target_idx]
    deductions = DeductionInput(pvd_rate=Decimal(str(pvd_rate)))

    tax_engine = build_tax_engine(tax_year=base_offer.tax_year)
    calc_engine = CalculationEngine(tax_engine=tax_engine, benefit_engine=BenefitEngine())
    neg_engine = NegotiationEngine(calc_engine)

    try:
        result = neg_engine.negotiate(
            NegotiationInput(
                base_offer=base_offer,
                target_offer=target_offer,
                deduction_input=deductions,
                margin_pct=Decimal(str(margin)),
                aggressive_margin_pct=Decimal(str(aggressive_margin)),
            )
        )
    except ValueError as exc:
        click.echo(f"[ERROR] {exc}", err=True)
        sys.exit(1)

    advice = generate_negotiation_advice(result)
    config = ReportConfig()
    ConsoleExporter().export(
        comparison=None,  # type: ignore[arg-type]
        config=config,
        negotiation=result,
        advice=advice,
    )
