"""
Recommendation engine.

Generates human-readable, contextual advice from comparison and negotiation
results. Follows the rule: never output only numbers — always explain why.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from app.models.comparison import ComparisonResult
from app.models.negotiation import NegotiationResult

logger = logging.getLogger(__name__)

_CURRENCY = "THB"
_MONTHS_ABBR = "mo"


def generate_comparison_advice(result: ComparisonResult) -> list[str]:
    """Generate a list of plain-English insight sentences from a comparison.

    Args:
        result: The ranked comparison result.

    Returns:
        List of human-readable advice strings, one insight per item.
    """
    advice: list[str] = []
    best = result.ranked_offers[0]
    best_res = best.result

    advice.append(
        f"🏆 {best_res.offer.company} ({best_res.offer.position}) is financially the "
        f"strongest offer with an effective monthly income of "
        f"฿{best_res.effective_monthly:,.2f} {_CURRENCY}."
    )

    for ranked in result.ranked_offers[1:]:
        res = ranked.result
        diff = ranked.diff_vs_best
        if diff is None:
            continue

        gap = abs(diff.effective_monthly_diff)
        pct = abs(diff.effective_monthly_pct)

        advice.append(
            f"📊 {res.offer.company}: effective monthly ฿{res.effective_monthly:,.2f} — "
            f"฿{gap:,.2f} ({pct:.1f}%) lower than {best_res.offer.company}."
        )

        if diff.tax_diff > Decimal(0):
            advice.append(
                f"   • {res.offer.company} has a HIGHER tax burden: "
                f"+฿{diff.tax_diff:,.2f}/year more tax paid."
            )
        elif diff.tax_diff < Decimal(0):
            advice.append(
                f"   • {res.offer.company} has a LOWER tax burden: "
                f"฿{abs(diff.tax_diff):,.2f}/year less tax paid."
            )

        if diff.benefit_value_diff < Decimal(0):
            advice.append(
                f"   • {res.offer.company} has fewer benefits worth "
                f"฿{abs(diff.benefit_value_diff):,.2f}/year less than {best_res.offer.company}."
            )
        elif diff.benefit_value_diff > Decimal(0):
            advice.append(
                f"   • {res.offer.company} has MORE benefits worth "
                f"฿{diff.benefit_value_diff:,.2f}/year extra."
            )

    # Highlight if lower-salary offer wins due to benefits
    for ranked in result.ranked_offers[1:]:
        res = ranked.result
        if (
            res.offer.monthly_salary > best_res.offer.monthly_salary
            and res.effective_monthly < best_res.effective_monthly
        ):
            advice.append(
                f"⚠️  {res.offer.company} has a HIGHER base salary "
                f"(฿{res.offer.monthly_salary:,.0f}/mo) but lower effective income "
                f"due to a heavier tax burden or fewer benefits."
            )

    return advice


def generate_negotiation_advice(result: NegotiationResult) -> list[str]:
    """Generate plain-English negotiation coaching from a negotiation result.

    Args:
        result: The negotiation engine output.

    Returns:
        List of human-readable advice strings.
    """
    advice: list[str] = []
    target_company = result.base_result.offer.company  # base = the offer to beat

    if result.is_already_better:
        advice.append(
            f"✅ The target offer already beats {target_company} at its current "
            f"salary of ฿{result.minimum_monthly_salary:,.0f}/mo — no negotiation needed."
        )
        return advice

    advice.append(
        f"🎯 To match {target_company}'s effective monthly income of "
        f"฿{result.base_effective_monthly:,.2f}, the target offer needs at least "
        f"฿{result.minimum_monthly_salary:,.0f}/mo gross salary."
    )
    advice.append(
        f"💡 Recommended asking salary: ฿{result.recommended_monthly_salary:,.0f}/mo "
        f"(฿{result.recommended_annual_salary:,.0f}/year) — gives you a comfortable "
        f"buffer above the break-even point."
    )
    advice.append(
        f"🚀 Aggressive asking salary: ฿{result.aggressive_monthly_salary:,.0f}/mo "
        f"(฿{result.aggressive_annual_salary:,.0f}/year) — use this as your opening "
        f"position in negotiations to leave room to concede."
    )
    advice.append(
        f"🔍 Binary search precision: {result.iterations_used} iterations to reach 1-THB accuracy."
    )
    return advice
