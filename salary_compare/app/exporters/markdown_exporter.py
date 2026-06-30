"""
Markdown exporter.

Writes a well-formatted Markdown report to a file (or stdout).
"""

from __future__ import annotations

import logging
import sys
from decimal import Decimal
from io import StringIO
from pathlib import Path

from app.models.comparison import ComparisonResult
from app.models.negotiation import NegotiationResult
from app.models.report import ReportConfig

logger = logging.getLogger(__name__)


def _fmt(value: Decimal) -> str:
    return f"฿{value:,.2f}"


class MarkdownExporter:
    """Generates a Markdown report file from comparison results."""

    def export(
        self,
        comparison: ComparisonResult,
        config: ReportConfig,
        negotiation: NegotiationResult | None = None,
        advice: list[str] | None = None,
    ) -> None:
        """Write Markdown report to file or stdout."""
        buf = StringIO()

        buf.write("# Salary Offer Comparison Report\n\n")

        self._write_summary_table(buf, comparison)

        if config.show_tax_breakdown:
            for ranked in comparison.ranked_offers:
                self._write_tax_breakdown(buf, ranked.result)

        if config.show_deduction_breakdown:
            for ranked in comparison.ranked_offers:
                self._write_deduction_breakdown(buf, ranked.result)

        if config.show_benefit_breakdown:
            for ranked in comparison.ranked_offers:
                self._write_benefit_breakdown(buf, ranked.result)

        if advice:
            buf.write("## Recommendations\n\n")
            for line in advice:
                buf.write(f"{line}\n\n")

        if negotiation and config.show_negotiation_summary:
            self._write_negotiation(buf, negotiation)

        content = buf.getvalue()

        if config.output_path:
            config.output_path.parent.mkdir(parents=True, exist_ok=True)
            config.output_path.write_text(content, encoding="utf-8")
            logger.info("Markdown report written to %s", config.output_path)
        else:
            sys.stdout.write(content)

    # ── Sections ──────────────────────────────────────────────────────────────

    @staticmethod
    def _write_summary_table(buf: StringIO, comparison: ComparisonResult) -> None:
        buf.write("## Comparison Summary\n\n")
        headers = [
            "Rank", "Company", "Position", "Gross/mo",
            "Tax/year", "Net/mo", "Benefits/year", "Effective/mo", "vs Best",
        ]
        buf.write("| " + " | ".join(headers) + " |\n")
        buf.write("|" + "|".join(["---"] * len(headers)) + "|\n")

        for ranked in comparison.ranked_offers:
            res = ranked.result
            diff_str = "**BEST**"
            if ranked.diff_vs_best:
                d = ranked.diff_vs_best
                diff_str = f"{d.effective_monthly_diff:+,.0f} ({d.effective_monthly_pct:+.1f}%)"
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(ranked.rank, f"#{ranked.rank}")
            row = [
                medal,
                res.offer.company,
                res.offer.position,
                _fmt(res.gross_monthly),
                _fmt(res.tax_result.total_tax),
                _fmt(res.net_monthly),
                _fmt(res.benefit_summary.total_annual),
                _fmt(res.effective_monthly),
                diff_str,
            ]
            buf.write("| " + " | ".join(row) + " |\n")
        buf.write("\n")

    @staticmethod
    def _write_tax_breakdown(buf: StringIO, result: "app.models.offer.OfferResult") -> None:  # type: ignore[name-defined]
        buf.write(f"## Tax Breakdown — {result.offer.company}\n\n")
        buf.write("| Bracket | Taxable Amount | Rate | Tax |\n")
        buf.write("|---|---|---|---|\n")
        for detail in result.tax_result.bracket_details:
            buf.write(
                f"| {detail.bracket.description} "
                f"| {_fmt(detail.taxable_in_bracket)} "
                f"| {detail.bracket.rate * 100:.0f}% "
                f"| {_fmt(detail.tax_amount)} |\n"
            )
        buf.write(
            f"| **TOTAL** | | **{result.tax_result.effective_rate * 100:.2f}% eff.** "
            f"| **{_fmt(result.tax_result.total_tax)}** |\n\n"
        )

    @staticmethod
    def _write_deduction_breakdown(buf: StringIO, result: "app.models.offer.OfferResult") -> None:  # type: ignore[name-defined]
        dr = result.tax_result.deduction_result
        buf.write(f"## Deductions — {result.offer.company}\n\n")
        buf.write("| Deduction Type | Amount/year |\n|---|---|\n")
        rows = [
            ("Employment Expense", dr.employment_expense),
            ("Personal Allowance", dr.personal_allowance),
            ("Spouse Allowance", dr.spouse_allowance),
            ("Child Allowance", dr.child_allowance),
            ("Parent Allowance", dr.parent_allowance),
            ("Provident Fund", dr.provident_fund),
            ("SSF", dr.ssf),
            ("RMF", dr.rmf),
            ("Life Insurance", dr.life_insurance),
            ("Health Insurance", dr.health_insurance),
            ("Social Security", dr.social_security),
            ("Mortgage Interest", dr.mortgage_interest),
            ("Donations", dr.donation),
        ]
        for name, amt in rows:
            if amt > Decimal(0):
                buf.write(f"| {name} | {_fmt(amt)} |\n")
        buf.write(f"| **TOTAL** | **{_fmt(dr.total)}** |\n\n")

    @staticmethod
    def _write_benefit_breakdown(buf: StringIO, result: "app.models.offer.OfferResult") -> None:  # type: ignore[name-defined]
        if not result.benefit_summary.benefits:
            return
        buf.write(f"## Benefits — {result.offer.company}\n\n")
        buf.write("| Benefit | Category | Monthly | Annual | Taxable |\n|---|---|---|---|---|\n")
        for b in result.benefit_summary.benefits:
            buf.write(
                f"| {b.name} | {b.category.value} "
                f"| {_fmt(b.monthly_value)} | {_fmt(b.annual_value)} "
                f"| {'Yes' if b.taxable else 'No'} |\n"
            )
        buf.write(
            f"| **Total** | | **{_fmt(result.benefit_summary.total_monthly)}** "
            f"| **{_fmt(result.benefit_summary.total_annual)}** | |\n\n"
        )

    @staticmethod
    def _write_negotiation(buf: StringIO, result: NegotiationResult) -> None:
        buf.write("## Negotiation Targets\n\n")
        buf.write("| Scenario | Monthly | Annual |\n|---|---|---|\n")
        buf.write(
            f"| Minimum (break-even) "
            f"| {_fmt(result.minimum_monthly_salary)} "
            f"| {_fmt(result.minimum_annual_salary)} |\n"
        )
        buf.write(
            f"| Recommended (+5%) "
            f"| {_fmt(result.recommended_monthly_salary)} "
            f"| {_fmt(result.recommended_annual_salary)} |\n"
        )
        buf.write(
            f"| Aggressive (+10%) "
            f"| {_fmt(result.aggressive_monthly_salary)} "
            f"| {_fmt(result.aggressive_annual_salary)} |\n\n"
        )


import app.models.offer  # noqa: E402
