"""
Thailand deduction calculator.

Pure functions that compute every legal Thai PIT deduction and return a fully
itemised :class:`~app.models.tax.DeductionResult`.  No side-effects, no global
state — all inputs supplied explicitly.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from app.models.deduction import DeductionInput
from app.models.tax import DeductionLimits, DeductionResult

logger = logging.getLogger(__name__)


def compute_deductions(
    gross_annual_income: Decimal,
    deduction_input: DeductionInput,
    limits: DeductionLimits,
    social_security_annual: Decimal,
) -> DeductionResult:
    """Compute every applicable Thai PIT deduction.

    Deductions are applied in the standard Thai Revenue Department order:
    employment expense → allowances → savings → insurance → other.

    Args:
        gross_annual_income: Total assessable annual income (before deductions).
        deduction_input: User-supplied deduction claim parameters.
        limits: Year-specific deduction caps from :class:`~app.models.tax.DeductionLimits`.
        social_security_annual: Actual annual SS employee contribution in THB.

    Returns:
        :class:`~app.models.tax.DeductionResult` with every deduction
        broken out individually. Amounts are capped at applicable limits.
    """

    # 1. Employment expense — 50% of gross, max 100,000
    employment_expense = min(
        gross_annual_income * limits.employment_expense_rate,
        limits.employment_expense_max,
    )

    # 2. Personal allowance — fixed
    personal_allowance = limits.personal_allowance

    # 3. Spouse allowance
    spouse_allowance = limits.spouse_allowance if deduction_input.has_spouse else Decimal(0)

    # 4. Child + education bonus
    child_allowance = _compute_child_allowance(deduction_input, limits)

    # 5. Parent allowance
    parent_allowance = _compute_parent_allowance(deduction_input, limits)

    # 6. Disabled person
    disabled_allowance = (
        limits.disabled_person_amount * Decimal(deduction_input.num_disabled_persons)
    )

    # 7. PVD — rate × gross, capped at 15% and 500,000; must apply combined limit
    pvd = _compute_pvd(gross_annual_income, deduction_input.pvd_rate, limits)

    # 8. SSF
    ssf = _compute_ssf(gross_annual_income, deduction_input.ssf_amount, limits)

    # 9. RMF
    rmf = _compute_rmf(gross_annual_income, deduction_input.rmf_amount, limits)

    # 10. GPF
    gpf = _compute_gpf(gross_annual_income, deduction_input.gpf_amount, limits)

    # Apply combined PVD+SSF+RMF+GPF cap
    pvd, ssf, rmf, gpf = _apply_retirement_combined_cap(pvd, ssf, rmf, gpf, limits)

    # 11. Life insurance
    life_ins = min(deduction_input.life_insurance_premium, limits.life_insurance_max)

    # 12. Health insurance
    health_ins = min(deduction_input.health_insurance_premium, limits.health_insurance_max)

    # 13. Parent health insurance
    parent_health = min(
        deduction_input.parent_health_insurance_premium,
        limits.parent_health_insurance_max,
    )

    # 14. Social Security (actual contribution, already capped by SS engine)
    ss = social_security_annual

    # 15. Mortgage interest
    mortgage = min(deduction_input.mortgage_interest, limits.mortgage_interest_max)

    # 16. Donation (general + education): 2× actual, max 10% of net income before donation
    net_before_donation = (
        gross_annual_income
        - employment_expense
        - personal_allowance
        - spouse_allowance
        - child_allowance
        - parent_allowance
        - disabled_allowance
        - pvd - ssf - rmf - gpf
        - life_ins - health_ins - parent_health
        - ss - mortgage
    )
    donation = _compute_donation(
        deduction_input.donation_amount + deduction_input.donation_education_amount,
        net_before_donation,
        limits,
    )

    # 17. Political donation
    political = min(deduction_input.political_donation, limits.political_donation_max)

    # 18. Easy E-Receipt (year-specific, may be 0)
    easy_e = min(deduction_input.easy_e_receipt_amount, limits.easy_e_receipt_max)

    result = DeductionResult(
        employment_expense=employment_expense,
        personal_allowance=personal_allowance,
        spouse_allowance=spouse_allowance,
        child_allowance=child_allowance,
        parent_allowance=parent_allowance,
        disabled_person_allowance=disabled_allowance,
        provident_fund=pvd,
        ssf=ssf,
        rmf=rmf,
        government_pension_fund=gpf,
        life_insurance=life_ins,
        health_insurance=health_ins,
        parent_health_insurance=parent_health,
        social_security=ss,
        mortgage_interest=mortgage,
        donation=donation,
        political_donation=political,
        easy_e_receipt=easy_e,
    )
    logger.debug(
        "Deductions computed: total=%s from gross=%s", result.total, gross_annual_income
    )
    return result


# ── Private helpers ───────────────────────────────────────────────────────────


def _compute_child_allowance(
    inp: DeductionInput, limits: DeductionLimits
) -> Decimal:
    base = limits.child_amount_per_child * Decimal(inp.num_children)
    bonus = limits.child_education_bonus_per_child * Decimal(
        inp.num_children_with_education_bonus
    )
    return base + bonus


def _compute_parent_allowance(
    inp: DeductionInput, limits: DeductionLimits
) -> Decimal:
    capped_parents = min(inp.num_parents, limits.max_parents)
    return limits.parent_amount_per_parent * Decimal(capped_parents)


def _compute_pvd(
    gross: Decimal, pvd_rate: Decimal, limits: DeductionLimits
) -> Decimal:
    if pvd_rate <= Decimal(0):
        return Decimal(0)
    effective_rate = min(pvd_rate, limits.pvd_max_rate)
    return min(gross * effective_rate, limits.pvd_max_amount)


def _compute_ssf(gross: Decimal, ssf_amount: Decimal, limits: DeductionLimits) -> Decimal:
    rate_cap = gross * limits.ssf_max_rate
    return min(ssf_amount, rate_cap, limits.ssf_max_amount)


def _compute_rmf(gross: Decimal, rmf_amount: Decimal, limits: DeductionLimits) -> Decimal:
    rate_cap = gross * limits.rmf_max_rate
    return min(rmf_amount, rate_cap, limits.rmf_max_amount)


def _compute_gpf(gross: Decimal, gpf_amount: Decimal, limits: DeductionLimits) -> Decimal:
    # GPF follows same rate/amount rules as PVD for deduction purposes
    return min(gpf_amount, limits.pvd_max_amount)


def _apply_retirement_combined_cap(
    pvd: Decimal,
    ssf: Decimal,
    rmf: Decimal,
    gpf: Decimal,
    limits: DeductionLimits,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Scale down retirement savings deductions to honour combined annual cap.

    Thai law caps total PVD + SSF + RMF + GPF deductions at 500,000 THB/year.
    When the combined total exceeds the cap, each component is scaled
    proportionally.
    """
    combined = pvd + ssf + rmf + gpf
    cap = limits.retirement_combined_max
    if combined <= cap:
        return pvd, ssf, rmf, gpf

    scale = cap / combined
    return (
        (pvd * scale).quantize(Decimal("0.01")),
        (ssf * scale).quantize(Decimal("0.01")),
        (rmf * scale).quantize(Decimal("0.01")),
        (gpf * scale).quantize(Decimal("0.01")),
    )


def _compute_donation(
    actual_donation: Decimal,
    net_before_donation: Decimal,
    limits: DeductionLimits,
) -> Decimal:
    if actual_donation <= Decimal(0):
        return Decimal(0)
    double_donation = actual_donation * limits.donation_rate
    net_cap = max(net_before_donation, Decimal(0)) * limits.donation_max_rate_of_net
    return min(double_donation, net_cap)
