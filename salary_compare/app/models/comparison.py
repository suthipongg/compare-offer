"""
Comparison domain models.

Result structures produced by the comparison engine after evaluating
multiple offers side-by-side.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from app.models.offer import OfferResult


@dataclass(frozen=True)
class OfferDiff:
    """Difference between two offer results (target minus baseline).

    All fields are signed: positive means ``target`` is better.
    """

    gross_annual_diff: Decimal
    net_annual_diff: Decimal
    net_monthly_diff: Decimal
    effective_annual_diff: Decimal
    effective_monthly_diff: Decimal
    tax_diff: Decimal
    benefit_value_diff: Decimal
    effective_monthly_pct: Decimal   # percentage diff relative to baseline


@dataclass(frozen=True)
class RankedOffer:
    """An offer result together with its rank in the comparison.

    Attributes:
        rank: 1 = best effective monthly income.
        result: The fully computed offer result.
        diff_vs_best: Difference compared to the rank-1 offer.
            ``None`` for the rank-1 offer itself.
    """

    rank: int
    result: OfferResult
    diff_vs_best: OfferDiff | None = None


@dataclass(frozen=True)
class ComparisonResult:
    """Complete multi-offer comparison output.

    Attributes:
        ranked_offers: Offers sorted by effective monthly income (best first).
        best: Convenience accessor for the rank-1 offer result.
        worst: Convenience accessor for the last-ranked offer result.
    """

    ranked_offers: tuple[RankedOffer, ...]

    def __post_init__(self) -> None:
        if not self.ranked_offers:
            raise ValueError("ComparisonResult requires at least one offer.")

    @property
    def best(self) -> OfferResult:
        """Offer with the highest effective monthly income."""
        return self.ranked_offers[0].result

    @property
    def worst(self) -> OfferResult:
        """Offer with the lowest effective monthly income."""
        return self.ranked_offers[-1].result

    def get_by_company(self, company: str) -> RankedOffer | None:
        """Look up a ranked offer by company name (case-insensitive)."""
        for ro in self.ranked_offers:
            if ro.result.offer.company.lower() == company.lower():
                return ro
        return None
