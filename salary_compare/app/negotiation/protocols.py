"""
Negotiation engine protocol.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.models.negotiation import NegotiationInput, NegotiationResult


@runtime_checkable
class INegotiationEngine(Protocol):
    """Protocol for salary negotiation strategies."""

    def negotiate(self, negotiation_input: NegotiationInput) -> NegotiationResult:
        """Find the minimum salary and recommended asking salaries.

        Args:
            negotiation_input: Parameters defining base and target offers.

        Returns:
            :class:`~app.models.negotiation.NegotiationResult` with all salary targets.
        """
        ...
