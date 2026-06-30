"""
Calculation engine.

Orchestrates the tax engine and benefit engine to produce a complete
:class:`~app.models.offer.OfferResult` from a single :class:`~app.models.offer.OfferInput`.

Every line item is computed transparently so reports can show a detailed
breakdown of where each number comes from.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from app.benefits.valuator import BenefitEngine
from app.engines.tax_engine import TaxEngine
from app.models.deduction import DeductionInput
from app.models.offer import OfferInput, OfferResult

logger = logging.getLogger(__name__)


class CalculationEngine:
    """Produces a fully computed :class:`~app.models.offer.OfferResult`.

    Args:
        tax_engine: A :class:`~app.engines.tax_engine.TaxEngine` configured
            for the appropriate tax year.
        benefit_engine: A :class:`~app.benefits.valuator.BenefitEngine`
            instance.
    """

    def __init__(
        self,
        tax_engine: TaxEngine,
        benefit_engine: BenefitEngine | None = None,
    ) -> None:
        self._tax_engine = tax_engine
        self._benefit_engine = benefit_engine or BenefitEngine()

    def calculate(
        self,
        offer: OfferInput,
        deduction_input: DeductionInput | None = None,
    ) -> OfferResult:
        """Compute the full financial breakdown for one offer.

        Calculation order:
        1. Benefit valuation (separate taxable/non-taxable).
        2. Total gross income (salary + bonus + OT + guaranteed bonus).
        3. Taxable income = gross + taxable benefits.
        4. Tax computation (delegates to TaxEngine).
        5. Social Security and PVD contributions.
        6. Net income = gross - tax - SS - PVD.
        7. Effective income = net + non-taxable benefits.

        Args:
            offer: The raw job offer input.
            deduction_input: Tax deduction parameters. Defaults to a baseline
                with no extra deductions (personal allowance still applied).

        Returns:
            :class:`~app.models.offer.OfferResult` with every component.
        """
        deductions = deduction_input or DeductionInput()

        # Step 1: Benefits
        benefit_summary = self._benefit_engine.valuate(offer.benefits)

        # Step 2: Gross income components
        gross_monthly = offer.monthly_salary
        gross_annual = gross_monthly * Decimal(12)

        guaranteed_bonus = offer.bonus.guaranteed_months * gross_monthly
        performance_bonus = offer.bonus.expected_annual_bonus * gross_monthly
        ot_annual = offer.ot_monthly * Decimal(12)
        commission_annual = offer.bonus.commission_annual

        total_gross_income = (
            gross_annual
            + guaranteed_bonus
            + performance_bonus
            + ot_annual
            + commission_annual
        )

        # Step 3: Taxable income = gross + taxable benefit value
        taxable_income = total_gross_income + benefit_summary.taxable_annual

        # Step 4: Tax computation
        tax_result = self._tax_engine.calculate(
            gross_annual_income=taxable_income,
            deduction_input=deductions,
            social_security_input=offer.social_security,
        )

        # Step 5: SS and PVD contributions
        ss_annual = tax_result.social_security_annual
        pvd_annual = (
            gross_monthly * offer.pvd.employee_rate * Decimal(12)
            if offer.pvd.enrolled
            else Decimal(0)
        )

        # Step 6: Net income (take-home cash)
        net_annual = total_gross_income - tax_result.total_tax - ss_annual - pvd_annual
        net_monthly = (net_annual / Decimal(12)).quantize(Decimal("0.01"))

        # Step 7: Effective income = net cash + non-taxable benefit value
        effective_annual = (net_annual + benefit_summary.non_taxable_annual).quantize(
            Decimal("0.01")
        )
        effective_monthly = (effective_annual / Decimal(12)).quantize(Decimal("0.01"))

        logger.debug(
            "CalculationEngine: company=%s gross_annual=%.2f net_annual=%.2f eff_monthly=%.2f",
            offer.company,
            float(total_gross_income),
            float(net_annual),
            float(effective_monthly),
        )

        return OfferResult(
            offer=offer,
            gross_monthly=gross_monthly,
            gross_annual=gross_annual,
            total_gross_income=total_gross_income,
            taxable_income=taxable_income,
            tax_result=tax_result,
            social_security_annual=ss_annual,
            pvd_annual=pvd_annual,
            benefit_summary=benefit_summary,
            net_annual=net_annual,
            net_monthly=net_monthly,
            effective_annual=effective_annual,
            effective_monthly=effective_monthly,
        )
