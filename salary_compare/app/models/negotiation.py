"""
Negotiation domain models.

Input and result structures for the negotiation engine, which determines
what salary Offer B must reach to match or beat Offer A.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.models.deduction import DeductionInput
from app.models.offer import OfferInput, OfferResult


@dataclass(frozen=True)
class NegotiationInput:
    """Parameters driving the negotiation calculation.

    The engine finds the minimum monthly salary for ``target_offer`` such
    that its effective monthly income meets or exceeds ``base_offer``'s.

    Attributes:
        base_offer: The reference offer to beat (e.g. your current best).
        target_offer: The offer being negotiated (salary will be solved for).
        deduction_input: Tax deduction parameters (shared for both offers).
        margin_pct: Optional extra margin above the minimum (e.g. 0.05 = +5%).
            Used to compute the "recommended" asking salary.
        aggressive_margin_pct: Larger margin for the aggressive asking salary
            (e.g. 0.10 = +10% above minimum).
    """

    base_offer: OfferInput
    target_offer: OfferInput
    deduction_input: DeductionInput
    margin_pct: Decimal = Decimal("0.05")
    aggressive_margin_pct: Decimal = Decimal("0.10")


@dataclass(frozen=True)
class NegotiationResult:
    """Output of the negotiation engine.

    All salary values are **monthly gross** in THB.

    Attributes:
        base_result: Computed result for the base (reference) offer.
        minimum_monthly_salary: Lowest salary at which target beats base
            (accuracy: 1 THB via binary search).
        recommended_monthly_salary: ``minimum + margin_pct`` rounded up to
            nearest 1,000 THB for a natural negotiation number.
        aggressive_monthly_salary: ``minimum + aggressive_margin_pct`` for
            a strong opening position.
        minimum_annual_salary: ``minimum_monthly_salary * 12``.
        recommended_annual_salary: ``recommended_monthly_salary * 12``.
        aggressive_annual_salary: ``aggressive_monthly_salary * 12``.
        base_effective_monthly: Effective monthly of the base offer.
        target_at_minimum_effective_monthly: Effective monthly of target at
            the minimum salary.
        iterations_used: Number of binary search iterations performed.
        is_already_better: True when target_offer already beats base_offer
            at its current salary (minimum = target's current salary).
    """

    base_result: OfferResult
    minimum_monthly_salary: Decimal
    recommended_monthly_salary: Decimal
    aggressive_monthly_salary: Decimal
    minimum_annual_salary: Decimal
    recommended_annual_salary: Decimal
    aggressive_annual_salary: Decimal
    base_effective_monthly: Decimal
    target_at_minimum_effective_monthly: Decimal
    iterations_used: int
    is_already_better: bool
