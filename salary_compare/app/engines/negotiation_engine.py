"""
Negotiation engine — public façade wrapping the binary search strategy.
"""

from __future__ import annotations

import logging

from app.engines.calculation_engine import CalculationEngine
from app.models.negotiation import NegotiationInput, NegotiationResult
from app.negotiation.binary_search import BinarySearchNegotiationEngine

logger = logging.getLogger(__name__)


class NegotiationEngine:
    """Delegates to :class:`~app.negotiation.binary_search.BinarySearchNegotiationEngine`.

    Satisfies :class:`~app.negotiation.protocols.INegotiationEngine` structurally.

    Args:
        calculation_engine: Pre-configured calculation engine.
    """

    def __init__(self, calculation_engine: CalculationEngine) -> None:
        self._strategy = BinarySearchNegotiationEngine(calculation_engine)

    def negotiate(self, negotiation_input: NegotiationInput) -> NegotiationResult:
        """Find minimum/recommended/aggressive salary targets.

        Args:
            negotiation_input: Configuration for the negotiation.

        Returns:
            :class:`~app.models.negotiation.NegotiationResult`.
        """
        logger.info(
            "NegotiationEngine.negotiate: base=%s target=%s",
            negotiation_input.base_offer.company,
            negotiation_input.target_offer.company,
        )
        return self._strategy.negotiate(negotiation_input)
