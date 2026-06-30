"""
Benefit engine — valuation implementation.

Aggregates all benefit objects in an offer into monthly and annual totals,
split by taxability. Zero external dependencies beyond models.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from app.models.benefit import Benefit, BenefitSummary

logger = logging.getLogger(__name__)


class BenefitEngine:
    """Computes aggregated benefit value for a set of benefits.

    Satisfies :class:`~app.benefits.protocols.IBenefitEngine` structurally.
    """

    def valuate(self, benefits: list[Benefit]) -> BenefitSummary:
        """Compute benefit totals split by taxability.

        Args:
            benefits: List of :class:`~app.models.benefit.Benefit` objects.

        Returns:
            :class:`~app.models.benefit.BenefitSummary` with:
            - ``total_monthly``: Sum of all monthly values.
            - ``total_annual``: Sum of all annual values.
            - ``taxable_annual``: Taxable portion.
            - ``non_taxable_annual``: Non-taxable portion.
        """
        if not benefits:
            return BenefitSummary(
                benefits=(),
                total_monthly=Decimal(0),
                total_annual=Decimal(0),
                taxable_annual=Decimal(0),
                non_taxable_annual=Decimal(0),
            )

        total_monthly = Decimal(0)
        total_annual = Decimal(0)
        taxable_annual = Decimal(0)
        non_taxable_annual = Decimal(0)

        for benefit in benefits:
            total_monthly += benefit.monthly_value
            total_annual += benefit.annual_value
            if benefit.taxable:
                taxable_annual += benefit.annual_value
            else:
                non_taxable_annual += benefit.annual_value

        summary = BenefitSummary(
            benefits=tuple(benefits),
            total_monthly=total_monthly.quantize(Decimal("0.01")),
            total_annual=total_annual.quantize(Decimal("0.01")),
            taxable_annual=taxable_annual.quantize(Decimal("0.01")),
            non_taxable_annual=non_taxable_annual.quantize(Decimal("0.01")),
        )

        logger.debug(
            "BenefitEngine: %d benefits, total_annual=%.2f, taxable=%.2f",
            len(benefits),
            float(total_annual),
            float(taxable_annual),
        )
        return summary
