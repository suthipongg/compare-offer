"""
CSV exporter.

Writes a flat CSV file with one row per offer for spreadsheet analysis.
"""

from __future__ import annotations

import csv
import io
import logging
import sys
from decimal import Decimal

from app.models.comparison import ComparisonResult
from app.models.negotiation import NegotiationResult
from app.models.report import ReportConfig

logger = logging.getLogger(__name__)

_FIELDNAMES = [
    "rank",
    "company",
    "position",
    "location",
    "gross_monthly",
    "gross_annual",
    "total_gross_income",
    "total_tax",
    "effective_tax_rate_pct",
    "social_security_annual",
    "pvd_annual",
    "benefit_total_annual",
    "benefit_taxable_annual",
    "benefit_non_taxable_annual",
    "net_annual",
    "net_monthly",
    "effective_annual",
    "effective_monthly",
    "effective_monthly_diff_vs_best",
    "effective_monthly_pct_vs_best",
]


class CsvExporter:
    """Exports comparison results to CSV format."""

    def export(
        self,
        comparison: ComparisonResult,
        config: ReportConfig,
        negotiation: NegotiationResult | None = None,
        advice: list[str] | None = None,
    ) -> None:
        """Write CSV to file or stdout."""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=_FIELDNAMES, lineterminator="\n")
        writer.writeheader()

        for ranked in comparison.ranked_offers:
            res = ranked.result
            diff_monthly = (
                str(ranked.diff_vs_best.effective_monthly_diff)
                if ranked.diff_vs_best
                else "0"
            )
            diff_pct = (
                str(ranked.diff_vs_best.effective_monthly_pct)
                if ranked.diff_vs_best
                else "0"
            )
            writer.writerow(
                {
                    "rank": ranked.rank,
                    "company": res.offer.company,
                    "position": res.offer.position,
                    "location": res.offer.location,
                    "gross_monthly": str(res.gross_monthly),
                    "gross_annual": str(res.gross_annual),
                    "total_gross_income": str(res.total_gross_income),
                    "total_tax": str(res.tax_result.total_tax),
                    "effective_tax_rate_pct": str(
                        (res.tax_result.effective_rate * Decimal(100)).quantize(
                            Decimal("0.01")
                        )
                    ),
                    "social_security_annual": str(res.social_security_annual),
                    "pvd_annual": str(res.pvd_annual),
                    "benefit_total_annual": str(res.benefit_summary.total_annual),
                    "benefit_taxable_annual": str(res.benefit_summary.taxable_annual),
                    "benefit_non_taxable_annual": str(
                        res.benefit_summary.non_taxable_annual
                    ),
                    "net_annual": str(res.net_annual),
                    "net_monthly": str(res.net_monthly),
                    "effective_annual": str(res.effective_annual),
                    "effective_monthly": str(res.effective_monthly),
                    "effective_monthly_diff_vs_best": diff_monthly,
                    "effective_monthly_pct_vs_best": diff_pct,
                }
            )

        content = output.getvalue()

        if config.output_path:
            config.output_path.parent.mkdir(parents=True, exist_ok=True)
            config.output_path.write_text(content, encoding="utf-8")
            logger.info("CSV report written to %s", config.output_path)
        else:
            sys.stdout.write(content)
