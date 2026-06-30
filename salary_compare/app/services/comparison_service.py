"""
Application services.

High-level orchestration layer between CLI and engines.
"""

from __future__ import annotations

import logging
from pathlib import Path

from app.benefits.valuator import BenefitEngine
from app.engines.calculation_engine import CalculationEngine
from app.engines.comparison_engine import ComparisonEngine
from app.engines.negotiation_engine import NegotiationEngine
from app.engines.recommendation_engine import (
    generate_comparison_advice,
    generate_negotiation_advice,
)
from app.engines.tax_engine import build_tax_engine
from app.exporters.console_exporter import ConsoleExporter
from app.exporters.csv_exporter import CsvExporter
from app.exporters.json_exporter import JsonExporter
from app.exporters.markdown_exporter import MarkdownExporter
from app.models.comparison import ComparisonResult
from app.models.deduction import DeductionInput
from app.models.negotiation import NegotiationInput, NegotiationResult
from app.models.offer import OfferInput, OfferResult
from app.models.report import ReportConfig, ReportFormat
from app.validators.offer_validator import DeductionValidator, OfferValidator

logger = logging.getLogger(__name__)


class ComparisonService:
    """Orchestrates the full comparison workflow.

    Wires together: validation → calculation → comparison →
    recommendation → export.
    """

    def __init__(self, config_dir: Path | None = None) -> None:
        self._config_dir = config_dir
        self._comparison_engine = ComparisonEngine()
        self._benefit_engine = BenefitEngine()

    def compare_and_export(
        self,
        offers: list[OfferInput],
        deduction_input: DeductionInput | None = None,
        report_config: ReportConfig | None = None,
        negotiation_base_idx: int | None = None,
        negotiation_target_idx: int | None = None,
    ) -> ComparisonResult:
        """End-to-end comparison: validate → compute → compare → export.

        Args:
            offers: List of job offers to compare (min 2).
            deduction_input: Shared deduction parameters.
            report_config: Report output settings.
            negotiation_base_idx: Index of the base (reference) offer for negotiation.
            negotiation_target_idx: Index of the target offer to find salary for.

        Returns:
            :class:`~app.models.comparison.ComparisonResult`.
        """
        deductions = deduction_input or DeductionInput()
        config = report_config or ReportConfig()

        # Validate all inputs
        for offer in offers:
            OfferValidator.validate(offer)
        DeductionValidator.validate(deductions)

        # Build per-offer tax engines (may differ by tax year)
        results: list[OfferResult] = []
        for offer in offers:
            tax_engine = build_tax_engine(
                tax_year=offer.tax_year, config_dir=self._config_dir
            )
            calc_engine = CalculationEngine(
                tax_engine=tax_engine, benefit_engine=self._benefit_engine
            )
            results.append(calc_engine.calculate(offer, deductions))

        comparison = self._comparison_engine.compare(results)
        advice = generate_comparison_advice(comparison)

        # Optional negotiation
        negotiation: NegotiationResult | None = None
        neg_advice: list[str] = []
        if (
            negotiation_base_idx is not None
            and negotiation_target_idx is not None
            and len(offers) > max(negotiation_base_idx, negotiation_target_idx)
        ):
            negotiation = self._run_negotiation(
                offers[negotiation_base_idx],
                offers[negotiation_target_idx],
                deductions,
            )
            neg_advice = generate_negotiation_advice(negotiation)

        all_advice = advice + neg_advice
        self._export(comparison, config, negotiation, all_advice)

        return comparison

    def _run_negotiation(
        self,
        base_offer: OfferInput,
        target_offer: OfferInput,
        deductions: DeductionInput,
    ) -> NegotiationResult:
        tax_engine = build_tax_engine(
            tax_year=base_offer.tax_year, config_dir=self._config_dir
        )
        calc_engine = CalculationEngine(tax_engine=tax_engine, benefit_engine=self._benefit_engine)
        neg_engine = NegotiationEngine(calc_engine)
        return neg_engine.negotiate(
            NegotiationInput(
                base_offer=base_offer,
                target_offer=target_offer,
                deduction_input=deductions,
            )
        )

    @staticmethod
    def _export(
        comparison: ComparisonResult,
        config: ReportConfig,
        negotiation: NegotiationResult | None,
        advice: list[str],
    ) -> None:
        exporters = {
            ReportFormat.CONSOLE: ConsoleExporter(),
            ReportFormat.MARKDOWN: MarkdownExporter(),
            ReportFormat.JSON: JsonExporter(),
            ReportFormat.CSV: CsvExporter(),
        }
        exporter = exporters.get(config.format, ConsoleExporter())
        exporter.export(comparison, config, negotiation, advice)
