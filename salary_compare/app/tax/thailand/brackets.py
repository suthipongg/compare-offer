"""
Thailand tax bracket calculator.

Pure functions that compute the tax contribution for each progressive bracket.
Zero side-effects, fully testable in isolation.
"""

from __future__ import annotations

from decimal import Decimal

from app.models.tax import BracketTaxDetail, TaxBracket


def compute_bracket_details(
    net_taxable_income: Decimal,
    brackets: tuple[TaxBracket, ...],
) -> tuple[BracketTaxDetail, ...]:
    """Apply progressive brackets to ``net_taxable_income``.

    Iterates brackets from lowest to highest. For each bracket, computes
    how much of the income falls within that bracket and multiplies by the
    marginal rate.

    Args:
        net_taxable_income: Income after all deductions. Floor is 0.
        brackets: Ordered tax brackets (lowest min_income first).

    Returns:
        Tuple of :class:`~app.models.tax.BracketTaxDetail` for every bracket
        that has a non-zero tax contribution. Brackets with zero taxable
        amount are excluded for report clarity.
    """
    if net_taxable_income <= Decimal(0):
        return ()

    details: list[BracketTaxDetail] = []
    for bracket in brackets:
        taxable_in_bracket = _taxable_amount_in_bracket(net_taxable_income, bracket)
        if taxable_in_bracket <= Decimal(0):
            continue
        tax_amount = (taxable_in_bracket * bracket.rate).quantize(Decimal("0.01"))
        details.append(
            BracketTaxDetail(
                bracket=bracket,
                taxable_in_bracket=taxable_in_bracket,
                tax_amount=tax_amount,
            )
        )
    return tuple(details)


def sum_bracket_tax(details: tuple[BracketTaxDetail, ...]) -> Decimal:
    """Sum all bracket tax amounts.

    Args:
        details: Bracket detail tuples from :func:`compute_bracket_details`.

    Returns:
        Total income tax in THB.
    """
    return sum((d.tax_amount for d in details), Decimal(0))


def _taxable_amount_in_bracket(net_income: Decimal, bracket: TaxBracket) -> Decimal:
    """Compute how much of ``net_income`` falls within a single bracket.

    Args:
        net_income: Total net taxable income.
        bracket: The bracket to evaluate.

    Returns:
        Amount (>= 0) subject to this bracket's marginal rate.
    """
    # Thai tax law range: min_income (e.g. 150,001) to max_income (e.g. 300,000).
    # The taxable amount within this bracket subtracts the previous bracket max (150,000), i.e., min_income - 1.
    lower_limit = bracket.min_income - Decimal("1") if bracket.min_income > Decimal("0") else Decimal("0")

    if net_income <= lower_limit:
        return Decimal(0)

    upper = bracket.max_income if bracket.max_income is not None else net_income

    return min(net_income, upper) - lower_limit
