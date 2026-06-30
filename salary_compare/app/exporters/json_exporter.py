"""
JSON exporter.

Serialises the full comparison (and optional negotiation) result to a
machine-readable JSON file or stdout. Decimal values are serialised as
strings to preserve precision.
"""

from __future__ import annotations

import json
import logging
import sys
from decimal import Decimal
from typing import Any

from app.models.comparison import ComparisonResult
from app.models.negotiation import NegotiationResult
from app.models.report import ReportConfig

logger = logging.getLogger(__name__)


class _DecimalEncoder(json.JSONEncoder):
    """Custom encoder: Decimal → str to avoid precision loss."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


def _offer_result_to_dict(result: "app.models.offer.OfferResult") -> dict:  # type: ignore[name-defined]
    offer = result.offer
    return {
        "company": offer.company,
        "position": offer.position,
        "location": offer.location,
        "gross_monthly": str(result.gross_monthly),
        "gross_annual": str(result.gross_annual),
        "total_gross_income": str(result.total_gross_income),
        "taxable_income": str(result.taxable_income),
        "tax": {
            "total_tax": str(result.tax_result.total_tax),
            "effective_rate": str(result.tax_result.effective_rate),
            "net_taxable_income": str(result.tax_result.net_taxable_income),
            "social_security_annual": str(result.tax_result.social_security_annual),
            "deductions": {
                "employment_expense": str(result.tax_result.deduction_result.employment_expense),
                "personal_allowance": str(result.tax_result.deduction_result.personal_allowance),
                "spouse_allowance": str(result.tax_result.deduction_result.spouse_allowance),
                "child_allowance": str(result.tax_result.deduction_result.child_allowance),
                "parent_allowance": str(result.tax_result.deduction_result.parent_allowance),
                "provident_fund": str(result.tax_result.deduction_result.provident_fund),
                "ssf": str(result.tax_result.deduction_result.ssf),
                "rmf": str(result.tax_result.deduction_result.rmf),
                "life_insurance": str(result.tax_result.deduction_result.life_insurance),
                "health_insurance": str(result.tax_result.deduction_result.health_insurance),
                "social_security": str(result.tax_result.deduction_result.social_security),
                "mortgage_interest": str(result.tax_result.deduction_result.mortgage_interest),
                "donation": str(result.tax_result.deduction_result.donation),
                "total": str(result.tax_result.deduction_result.total),
            },
            "brackets": [
                {
                    "description": d.bracket.description,
                    "rate": str(d.bracket.rate),
                    "taxable_in_bracket": str(d.taxable_in_bracket),
                    "tax_amount": str(d.tax_amount),
                }
                for d in result.tax_result.bracket_details
            ],
        },
        "pvd_annual": str(result.pvd_annual),
        "benefits": {
            "total_monthly": str(result.benefit_summary.total_monthly),
            "total_annual": str(result.benefit_summary.total_annual),
            "taxable_annual": str(result.benefit_summary.taxable_annual),
            "non_taxable_annual": str(result.benefit_summary.non_taxable_annual),
            "items": [
                {
                    "name": b.name,
                    "category": b.category.value,
                    "monthly_value": str(b.monthly_value),
                    "annual_value": str(b.annual_value),
                    "taxable": b.taxable,
                }
                for b in result.benefit_summary.benefits
            ],
        },
        "net_annual": str(result.net_annual),
        "net_monthly": str(result.net_monthly),
        "effective_annual": str(result.effective_annual),
        "effective_monthly": str(result.effective_monthly),
    }


class JsonExporter:
    """Serialises comparison results to JSON."""

    def export(
        self,
        comparison: ComparisonResult,
        config: ReportConfig,
        negotiation: NegotiationResult | None = None,
        advice: list[str] | None = None,
    ) -> None:
        """Write JSON output to file or stdout."""
        payload: dict = {
            "ranked_offers": [
                {
                    "rank": ranked.rank,
                    "diff_vs_best": (
                        {
                            "effective_monthly_diff": str(
                                ranked.diff_vs_best.effective_monthly_diff
                            ),
                            "effective_monthly_pct": str(
                                ranked.diff_vs_best.effective_monthly_pct
                            ),
                            "net_annual_diff": str(ranked.diff_vs_best.net_annual_diff),
                            "tax_diff": str(ranked.diff_vs_best.tax_diff),
                            "benefit_value_diff": str(
                                ranked.diff_vs_best.benefit_value_diff
                            ),
                        }
                        if ranked.diff_vs_best
                        else None
                    ),
                    "result": _offer_result_to_dict(ranked.result),
                }
                for ranked in comparison.ranked_offers
            ],
            "advice": advice or [],
        }

        if negotiation:
            payload["negotiation"] = {
                "minimum_monthly_salary": str(negotiation.minimum_monthly_salary),
                "recommended_monthly_salary": str(negotiation.recommended_monthly_salary),
                "aggressive_monthly_salary": str(negotiation.aggressive_monthly_salary),
                "minimum_annual_salary": str(negotiation.minimum_annual_salary),
                "recommended_annual_salary": str(negotiation.recommended_annual_salary),
                "aggressive_annual_salary": str(negotiation.aggressive_annual_salary),
                "base_effective_monthly": str(negotiation.base_effective_monthly),
                "iterations_used": negotiation.iterations_used,
                "is_already_better": negotiation.is_already_better,
            }

        content = json.dumps(payload, ensure_ascii=False, indent=2, cls=_DecimalEncoder)

        if config.output_path:
            config.output_path.parent.mkdir(parents=True, exist_ok=True)
            config.output_path.write_text(content, encoding="utf-8")
            logger.info("JSON report written to %s", config.output_path)
        else:
            sys.stdout.write(content)
            sys.stdout.write("\n")


import app.models.offer  # noqa: E402
