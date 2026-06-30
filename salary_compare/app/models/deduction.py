"""
Deduction input model.

Captures all user-provided data needed to compute tax deductions.
Separated from the Offer model so deductions can be shared across
multiple offers (e.g., same family situation regardless of company).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class DeductionInput:
    """User-supplied deduction parameters for Thai PIT calculation.

    All monetary values in THB. Boolean flags control whether an allowance
    is claimed.  Validation is performed by
    :class:`~app.validators.tax_validator.DeductionValidator`.

    Attributes:
        has_spouse: Claim spouse allowance (spouse must have no income).
        num_children: Number of children (each worth 30,000 THB).
        num_children_with_education_bonus: Subset of children born ≥ 2018
            who are studying, qualifying for additional 2,000 THB each.
        num_parents: Number of parents with taxpayer care (max 4, age ≥ 60).
        num_disabled_persons: Disabled/incapacitated dependants (60,000 each).
        pvd_rate: Provident Fund contribution as a fraction of monthly salary
            (e.g. 0.05 for 5%). Applied annually. Max 15%, max 500,000 THB.
        ssf_amount: Super Saving Fund annual contribution in THB.
        rmf_amount: Retirement Mutual Fund annual contribution in THB.
        gpf_amount: Government Pension Fund annual contribution in THB.
        life_insurance_premium: Annual life insurance premium paid (max 100,000).
        health_insurance_premium: Annual health insurance premium (max 25,000).
        parent_health_insurance_premium: Annual parent health insurance (max 15,000).
        mortgage_interest: Annual home mortgage interest paid (max 100,000).
        donation_amount: Actual amount donated to approved charities.
        donation_education_amount: Actual amount donated to education funds.
        political_donation: Amount donated to political parties (max 10,000).
        easy_e_receipt_amount: Purchases qualifying for Easy E-Receipt stimulus.
    """

    has_spouse: bool = False
    num_children: int = 0
    num_children_with_education_bonus: int = 0
    num_parents: int = 0
    num_disabled_persons: int = 0

    pvd_rate: Decimal = Decimal(0)          # fraction, e.g. Decimal("0.05")

    ssf_amount: Decimal = Decimal(0)
    rmf_amount: Decimal = Decimal(0)
    gpf_amount: Decimal = Decimal(0)

    life_insurance_premium: Decimal = Decimal(0)
    health_insurance_premium: Decimal = Decimal(0)
    parent_health_insurance_premium: Decimal = Decimal(0)

    mortgage_interest: Decimal = Decimal(0)

    donation_amount: Decimal = Decimal(0)
    donation_education_amount: Decimal = Decimal(0)
    political_donation: Decimal = Decimal(0)
    easy_e_receipt_amount: Decimal = Decimal(0)
