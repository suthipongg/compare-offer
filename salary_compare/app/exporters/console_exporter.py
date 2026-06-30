"""
Console exporter.

Renders a rich, coloured terminal report using the ``rich`` library.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from app.models.comparison import ComparisonResult
from app.models.negotiation import NegotiationResult
from app.models.offer import OfferResult
from app.models.report import ReportConfig

logger = logging.getLogger(__name__)

_CONSOLE = Console()


def _fmt(value: Decimal, symbol: str = "฿") -> str:
    return f"{symbol}{value:,.2f}"


class ConsoleExporter:
    """Renders comparison results to the terminal using Rich."""

    def export(
        self,
        comparison: ComparisonResult | None,
        config: ReportConfig,
        negotiation: NegotiationResult | None = None,
        advice: list[str] | None = None,
    ) -> None:
        """Print all report sections to stdout."""
        _CONSOLE.print()
        _CONSOLE.print(
            Panel.fit(
                "[bold cyan]Salary Offer Comparison & Negotiation Calculator[/bold cyan]",
                border_style="cyan",
            )
        )

        if comparison is not None:
            self._render_comparison_table(comparison, config)

            if config.show_tax_breakdown:
                for ranked in comparison.ranked_offers:
                    self._render_tax_breakdown(ranked.result, config)

            if config.show_deduction_breakdown:
                for ranked in comparison.ranked_offers:
                    self._render_deduction_breakdown(ranked.result, config)

            if config.show_benefit_breakdown:
                for ranked in comparison.ranked_offers:
                    self._render_benefit_breakdown(ranked.result, config)

        if advice:
            self._render_advice(advice)

        if negotiation and config.show_negotiation_summary:
            self._render_negotiation(negotiation, config)

    # ── Sections ──────────────────────────────────────────────────────────────

    @staticmethod
    def _render_comparison_table(
        comparison: ComparisonResult, config: ReportConfig
    ) -> None:
        table = Table(
            title="📊 Offer Comparison Summary",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Rank", style="bold yellow", justify="center")
        table.add_column("Company", style="bold")
        table.add_column("Position")
        table.add_column("Gross/mo", justify="right")
        table.add_column("Tax/year", justify="right", style="red")
        table.add_column("Net/mo", justify="right", style="green")
        table.add_column("Benefits/year", justify="right", style="blue")
        table.add_column("Effective/mo", justify="right", style="bold green")
        table.add_column("vs Best", justify="right")

        for ranked in comparison.ranked_offers:
            res = ranked.result
            diff_str = ""
            if ranked.diff_vs_best is not None:
                diff = ranked.diff_vs_best.effective_monthly_diff
                pct = ranked.diff_vs_best.effective_monthly_pct
                color = "green" if diff >= Decimal(0) else "red"
                diff_str = f"[{color}]{diff:+,.0f} ({pct:+.1f}%)[/{color}]"

            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(ranked.rank, f"#{ranked.rank}")
            table.add_row(
                medal,
                res.offer.company,
                res.offer.position,
                _fmt(res.gross_monthly),
                _fmt(res.tax_result.total_tax),
                _fmt(res.net_monthly),
                _fmt(res.benefit_summary.total_annual),
                _fmt(res.effective_monthly),
                diff_str or "[bold green]BEST[/bold green]",
            )

        _CONSOLE.print(table)
        _CONSOLE.print()

    @staticmethod
    def _render_tax_breakdown(result: OfferResult, config: ReportConfig) -> None:
        table = Table(
            title=f"🧾 Tax Breakdown — {result.offer.company}",
            box=box.SIMPLE_HEAVY,
            show_header=True,
            header_style="bold red",
        )
        table.add_column("Bracket")
        table.add_column("Taxable Amount", justify="right")
        table.add_column("Rate", justify="right")
        table.add_column("Tax", justify="right")

        for detail in result.tax_result.bracket_details:
            table.add_row(
                detail.bracket.description,
                _fmt(detail.taxable_in_bracket),
                f"{detail.bracket.rate * 100:.0f}%",
                _fmt(detail.tax_amount),
            )

        table.add_section()
        table.add_row(
            "[bold]TOTAL TAX[/bold]",
            "",
            f"[bold]{result.tax_result.effective_rate * 100:.2f}% eff.[/bold]",
            f"[bold]{_fmt(result.tax_result.total_tax)}[/bold]",
        )
        _CONSOLE.print(table)
        _CONSOLE.print()

    @staticmethod
    def _render_deduction_breakdown(result: OfferResult, config: ReportConfig) -> None:
        dr = result.tax_result.deduction_result
        table = Table(
            title=f"📋 Deductions — {result.offer.company}",
            box=box.SIMPLE_HEAVY,
            show_header=True,
            header_style="bold blue",
        )
        table.add_column("Deduction Type")
        table.add_column("Amount/year", justify="right")

        rows = [
            ("Employment Expense", dr.employment_expense),
            ("Personal Allowance", dr.personal_allowance),
            ("Spouse Allowance", dr.spouse_allowance),
            ("Child Allowance", dr.child_allowance),
            ("Parent Allowance", dr.parent_allowance),
            ("Disabled Person Allowance", dr.disabled_person_allowance),
            ("Provident Fund (PVD)", dr.provident_fund),
            ("SSF", dr.ssf),
            ("RMF", dr.rmf),
            ("Govt Pension Fund (GPF)", dr.government_pension_fund),
            ("Life Insurance", dr.life_insurance),
            ("Health Insurance", dr.health_insurance),
            ("Parent Health Insurance", dr.parent_health_insurance),
            ("Social Security", dr.social_security),
            ("Mortgage Interest", dr.mortgage_interest),
            ("Donations", dr.donation),
            ("Political Donation", dr.political_donation),
            ("Easy E-Receipt", dr.easy_e_receipt),
        ]
        for name, amount in rows:
            if amount > Decimal(0):
                table.add_row(name, _fmt(amount))

        table.add_section()
        table.add_row("[bold]TOTAL DEDUCTIONS[/bold]", f"[bold]{_fmt(dr.total)}[/bold]")
        _CONSOLE.print(table)
        _CONSOLE.print()

    @staticmethod
    def _render_benefit_breakdown(result: OfferResult, config: ReportConfig) -> None:
        if not result.benefit_summary.benefits:
            return

        table = Table(
            title=f"🎁 Benefits — {result.offer.company}",
            box=box.SIMPLE_HEAVY,
            show_header=True,
            header_style="bold blue",
        )
        table.add_column("Benefit")
        table.add_column("Category")
        table.add_column("Monthly", justify="right")
        table.add_column("Annual", justify="right")
        table.add_column("Taxable", justify="center")

        for benefit in result.benefit_summary.benefits:
            taxable_str = "✅" if benefit.taxable else "❌"
            table.add_row(
                benefit.name,
                benefit.category.value,
                _fmt(benefit.monthly_value),
                _fmt(benefit.annual_value),
                taxable_str,
            )
        table.add_section()
        table.add_row(
            "[bold]TOTAL[/bold]",
            "",
            f"[bold]{_fmt(result.benefit_summary.total_monthly)}[/bold]",
            f"[bold]{_fmt(result.benefit_summary.total_annual)}[/bold]",
            "",
        )
        _CONSOLE.print(table)
        _CONSOLE.print()

    @staticmethod
    def _render_advice(advice: list[str]) -> None:
        panel_content = "\n".join(advice)
        _CONSOLE.print(Panel(panel_content, title="💬 Recommendations", border_style="yellow"))
        _CONSOLE.print()

    @staticmethod
    def _render_negotiation(result: NegotiationResult, config: ReportConfig) -> None:
        table = Table(
            title="🤝 Negotiation Targets",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("Scenario")
        table.add_column("Monthly Salary", justify="right")
        table.add_column("Annual Salary", justify="right")

        table.add_row(
            "🎯 Minimum (break-even)",
            _fmt(result.minimum_monthly_salary),
            _fmt(result.minimum_annual_salary),
        )
        table.add_row(
            "💡 Recommended (+5%)",
            _fmt(result.recommended_monthly_salary),
            _fmt(result.recommended_annual_salary),
        )
        table.add_row(
            "🚀 Aggressive (+10%)",
            _fmt(result.aggressive_monthly_salary),
            _fmt(result.aggressive_annual_salary),
        )
        _CONSOLE.print(table)
        _CONSOLE.print()
