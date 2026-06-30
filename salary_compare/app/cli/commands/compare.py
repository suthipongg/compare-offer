"""
``salary compare`` command.

Accepts a JSON file containing a list of offer definitions and runs the
full comparison + optional negotiation workflow.

JSON format (array of offer objects):

    [
      {
        "company": "Acme Corp",
        "position": "Senior Engineer",
        "location": "Bangkok",
        "monthly_salary": 120000,
        "tax_year": 2025,
        "pvd": { "enrolled": true, "employee_rate": 0.05, "employer_rate": 0.05 },
        "social_security": { "enrolled": true },
        "bonus": { "guaranteed_months": 1, "performance_min_months": 0, "performance_max_months": 3 },
        "benefits": [
          { "name": "Meal Allowance", "category": "food", "monthly_value": 2000, "taxable": false }
        ]
      }
    ]
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

import click

from app.cli.prompts.offer_loader import load_offers_from_dict
from app.models.deduction import DeductionInput
from app.models.report import ReportConfig, ReportFormat
from app.services.comparison_service import ComparisonService


@click.command(name="compare")
@click.argument("offers_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["console", "markdown", "json", "csv"], case_sensitive=False),
    default="console",
    show_default=True,
    help="Output report format.",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(path_type=Path),
    default=None,
    help="Output file path (required for non-console formats).",
)
@click.option(
    "--negotiate-base",
    "neg_base",
    type=int,
    default=None,
    help="0-based index of the base offer for negotiation.",
)
@click.option(
    "--negotiate-target",
    "neg_target",
    type=int,
    default=None,
    help="0-based index of the target offer for negotiation.",
)
@click.option(
    "--pvd-rate",
    type=float,
    default=0.0,
    show_default=True,
    help="Personal PVD contribution rate for deductions (0.0–0.15).",
)
@click.option(
    "--no-tax-breakdown",
    is_flag=True,
    default=False,
    help="Omit per-bracket tax breakdown from report.",
)
@click.option(
    "--no-benefit-breakdown",
    is_flag=True,
    default=False,
    help="Omit benefit detail table from report.",
)
def compare(
    offers_file: Path,
    output_format: str,
    output_path: Path | None,
    neg_base: int | None,
    neg_target: int | None,
    pvd_rate: float,
    no_tax_breakdown: bool,
    no_benefit_breakdown: bool,
) -> None:
    """Compare offers defined in OFFERS_FILE (JSON).

    OFFERS_FILE must be a JSON array of offer objects.
    At least 2 offers are required.
    """
    try:
        raw = json.loads(offers_file.read_text(encoding="utf-8"))
        offers = load_offers_from_dict(raw)
    except (json.JSONDecodeError, KeyError, ValueError) as exc:
        click.echo(f"[ERROR] Failed to parse offers file: {exc}", err=True)
        sys.exit(1)

    deductions = DeductionInput(pvd_rate=Decimal(str(pvd_rate)))

    fmt = ReportFormat(output_format.lower())
    report_cfg = ReportConfig(
        format=fmt,
        output_path=output_path,
        show_tax_breakdown=not no_tax_breakdown,
        show_benefit_breakdown=not no_benefit_breakdown,
    )

    service = ComparisonService()
    try:
        service.compare_and_export(
            offers=offers,
            deduction_input=deductions,
            report_config=report_cfg,
            negotiation_base_idx=neg_base,
            negotiation_target_idx=neg_target,
        )
    except ValueError as exc:
        click.echo(f"[ERROR] {exc}", err=True)
        sys.exit(1)
