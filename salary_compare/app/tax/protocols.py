"""
Tax engine protocols.

Defines the structural interface (Protocol) that every tax engine
implementation must satisfy. Concrete engines are registered via
dependency injection — callers never depend on a concrete class.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol, runtime_checkable

from app.models.deduction import DeductionInput
from app.models.tax import TaxResult


@runtime_checkable
class ITaxEngine(Protocol):
    """Protocol for income tax computation engines.

    Any class that implements ``calculate`` with the matching signature is
    considered a valid ``ITaxEngine`` — no inheritance required.
    """

    def calculate(
        self,
        gross_annual_income: Decimal,
        deduction_input: DeductionInput,
    ) -> TaxResult:
        """Compute the full tax liability for a given income and deductions.

        Args:
            gross_annual_income: Total assessable annual income in THB.
                Includes salary, taxable bonuses, and taxable benefit values.
            deduction_input: User-supplied deduction parameters.

        Returns:
            :class:`~app.models.tax.TaxResult` containing detailed breakdown
            of deductions applied, net taxable income, per-bracket tax, and
            total tax owed.
        """
        ...
