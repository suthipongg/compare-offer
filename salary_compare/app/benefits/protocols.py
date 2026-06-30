"""
Benefit engine protocols.

Structural interface for benefit valuation implementations.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.models.benefit import Benefit, BenefitSummary


@runtime_checkable
class IBenefitEngine(Protocol):
    """Protocol for benefit valuation engines."""

    def valuate(self, benefits: list[Benefit]) -> BenefitSummary:
        """Compute aggregate benefit value and split taxable/non-taxable.

        Args:
            benefits: List of individual benefit objects.

        Returns:
            :class:`~app.models.benefit.BenefitSummary` with totals.
        """
        ...
