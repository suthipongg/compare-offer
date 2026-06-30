"""
Thailand Personal Income Tax calculator.

Orchestrates bracket computation, deduction computation, and Social Security
into a single :class:`TaxResult`. This class satisfies the
:class:`~app.tax.protocols.ITaxEngine` Protocol.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from app.constants.thailand import (
    SS_EMPLOYEE_RATE,
    SS_MAX_ANNUAL_CONTRIBUTION,
    SS_MAX_MONTHLY_CONTRIBUTION,
    SS_MAX_MONTHLY_WAGE,
)
from app.models.deduction import DeductionInput
from app.models.offer import SocialSecurityInput
from app.models.tax import TaxResult, TaxYearConfig
from app.tax.thailand.brackets import compute_bracket_details, sum_bracket_tax
from app.tax.thailand.deductions import compute_deductions

logger = logging.getLogger(__name__)


class ThailandTaxCalculator:
    """Computes Thai Personal Income Tax for a given tax year.

    Satisfies :class:`~app.tax.protocols.ITaxEngine` structurally.

    Args:
        config: Tax year configuration loaded from YAML.
    """

    def __init__(self, config: TaxYearConfig) -> None:
        self._config = config

    # ── Public API ────────────────────────────────────────────────────────────

    def calculate(
        self,
        gross_annual_income: Decimal,
        deduction_input: DeductionInput,
        social_security_input: SocialSecurityInput | None = None,
    ) -> TaxResult:
        """Compute full Thai PIT liability.

        Args:
            gross_annual_income: All assessable income for the year in THB.
            deduction_input: Deduction claim parameters.
            social_security_input: SS enrolment details.
                Defaults to enrolled at 5% if ``None``.

        Returns:
            :class:`~app.models.tax.TaxResult` with complete breakdown.
        """
        if gross_annual_income < Decimal(0):
            raise ValueError(
                f"gross_annual_income must be >= 0, got {gross_annual_income}"
            )

        ss_input = social_security_input or SocialSecurityInput()
        ss_annual = self._compute_social_security(gross_annual_income, ss_input)

        deduction_result = compute_deductions(
            gross_annual_income=gross_annual_income,
            deduction_input=deduction_input,
            limits=self._config.deduction_limits,
            social_security_annual=ss_annual,
        )

        net_taxable = max(
            gross_annual_income - deduction_result.total, Decimal(0)
        )

        bracket_details = compute_bracket_details(net_taxable, self._config.brackets)
        total_tax = sum_bracket_tax(bracket_details)

        effective_rate = (
            (total_tax / gross_annual_income).quantize(Decimal("0.0001"))
            if gross_annual_income > Decimal(0)
            else Decimal(0)
        )

        logger.debug(
            "ThailandTaxCalculator: year=%d gross=%.2f net_taxable=%.2f tax=%.2f",
            self._config.tax_year,
            float(gross_annual_income),
            float(net_taxable),
            float(total_tax),
        )

        return TaxResult(
            gross_annual_income=gross_annual_income,
            deduction_result=deduction_result,
            net_taxable_income=net_taxable,
            bracket_details=bracket_details,
            total_tax=total_tax,
            effective_rate=effective_rate,
            social_security_annual=ss_annual,
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _compute_social_security(
        gross_annual_income: Decimal,
        ss_input: SocialSecurityInput,
    ) -> Decimal:
        """Compute annual employee Social Security contribution.

        SS is computed on **monthly** wage capped at 15,000 THB, then
        multiplied by 12. The contribution rate is typically 5%.

        Args:
            gross_annual_income: Annual income (used to derive implied monthly).
            ss_input: SS enrolment parameters.

        Returns:
            Annual SS contribution in THB, capped at 9,000 THB.
        """
        if not ss_input.enrolled:
            return Decimal(0)

        monthly_wage = gross_annual_income / Decimal(12)
        capped_wage = min(monthly_wage, SS_MAX_MONTHLY_WAGE)
        monthly_contribution = min(
            capped_wage * ss_input.contribution_rate,
            SS_MAX_MONTHLY_CONTRIBUTION,
        )
        annual_contribution = min(
            monthly_contribution * Decimal(12),
            SS_MAX_ANNUAL_CONTRIBUTION,
        )
        return annual_contribution.quantize(Decimal("0.01"))
