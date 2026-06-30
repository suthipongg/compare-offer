"""
Binary search negotiation strategy.

Given a base (reference) offer and a target offer, find the minimum monthly
salary the target offer must reach so that its effective monthly income
matches or exceeds the base offer.

Accuracy: 1 THB (binary search stops when the search window is <= 1 THB).
"""

from __future__ import annotations

import copy
import logging
from decimal import Decimal

from app.engines.calculation_engine import CalculationEngine
from app.models.negotiation import NegotiationInput, NegotiationResult

logger = logging.getLogger(__name__)

#: Convergence threshold — stop when hi - lo <= this value (in THB).
_TOLERANCE = Decimal("1")
#: Safety ceiling: search up to this monthly salary.
_MAX_SALARY = Decimal("10_000_000")


class BinarySearchNegotiationEngine:
    """Finds minimum salary via binary search with 1 THB precision.

    Satisfies :class:`~app.negotiation.protocols.INegotiationEngine` structurally.

    Args:
        calculation_engine: A configured :class:`~app.engines.calculation_engine.CalculationEngine`.
    """

    def __init__(self, calculation_engine: CalculationEngine) -> None:
        self._engine = calculation_engine

    def negotiate(self, negotiation_input: NegotiationInput) -> NegotiationResult:
        """Execute binary search to find salary targets.

        Steps:
        1. Compute the base offer's effective monthly income.
        2. Check if target already beats base at current salary.
        3. Binary search: adjust target salary until effective income matches.
        4. Derive recommended (min + margin) and aggressive (min + aggressive_margin).

        Args:
            negotiation_input: Contains base/target offers and margin config.

        Returns:
            :class:`~app.models.negotiation.NegotiationResult` with all targets.

        Raises:
            ValueError: When target's effective income cannot exceed base even
                at the ``_MAX_SALARY`` ceiling.
        """
        inp = negotiation_input

        # Step 1: Compute base offer result
        base_result = self._engine.calculate(inp.base_offer, inp.deduction_input)
        target_goal = base_result.effective_monthly

        logger.info(
            "Negotiation target: base=%s eff_monthly=%.2f, target=%s current_salary=%.2f",
            inp.base_offer.company,
            float(target_goal),
            inp.target_offer.company,
            float(inp.target_offer.monthly_salary),
        )

        # Step 2: Check if target already wins at current salary
        current_target_result = self._engine.calculate(inp.target_offer, inp.deduction_input)
        if current_target_result.effective_monthly >= target_goal:
            return self._build_result(
                base_result=base_result,
                minimum_salary=inp.target_offer.monthly_salary,
                target_at_min=current_target_result,
                inp=inp,
                iterations=0,
                is_already_better=True,
            )

        # Step 3: Binary search
        lo = inp.target_offer.monthly_salary
        hi = _MAX_SALARY
        iterations = 0

        # Sanity check — does target beat base at ceiling?
        ceiling_result = self._engine.calculate(
            self._with_salary(inp.target_offer, hi), inp.deduction_input
        )
        if ceiling_result.effective_monthly < target_goal:
            raise ValueError(
                f"Target offer '{inp.target_offer.company}' cannot beat "
                f"'{inp.base_offer.company}' even at {_MAX_SALARY:,} THB/month. "
                "Check benefit structures."
            )

        while (hi - lo) > _TOLERANCE:
            mid = ((lo + hi) / Decimal(2)).quantize(Decimal("1"))
            trial_offer = self._with_salary(inp.target_offer, mid)
            trial_result = self._engine.calculate(trial_offer, inp.deduction_input)

            if trial_result.effective_monthly >= target_goal:
                hi = mid
            else:
                lo = mid
            iterations += 1

        minimum_salary = hi.quantize(Decimal("1"))
        target_at_min = self._engine.calculate(
            self._with_salary(inp.target_offer, minimum_salary), inp.deduction_input
        )

        logger.info(
            "Binary search converged: min_salary=%.0f iterations=%d",
            float(minimum_salary),
            iterations,
        )

        return self._build_result(
            base_result=base_result,
            minimum_salary=minimum_salary,
            target_at_min=target_at_min,
            inp=inp,
            iterations=iterations,
            is_already_better=False,
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _with_salary(offer: "app.models.offer.OfferInput", salary: Decimal):  # type: ignore[name-defined]
        """Return a copy of ``offer`` with ``monthly_salary`` replaced."""
        import dataclasses  # local import to avoid circular dependency at module level

        return dataclasses.replace(offer, monthly_salary=salary)

    @staticmethod
    def _recommended_salary(minimum: Decimal, margin_pct: Decimal) -> Decimal:
        """Compute asking salary: minimum × (1 + margin), rounded up to nearest 1,000."""
        raw = minimum * (Decimal(1) + margin_pct)
        # Round up to nearest 1,000 THB for a natural negotiation number
        remainder = raw % Decimal(1000)
        if remainder == Decimal(0):
            return raw
        return raw - remainder + Decimal(1000)

    def _build_result(
        self,
        base_result: "app.models.offer.OfferResult",  # type: ignore[name-defined]
        minimum_salary: Decimal,
        target_at_min: "app.models.offer.OfferResult",  # type: ignore[name-defined]
        inp: NegotiationInput,
        iterations: int,
        is_already_better: bool,
    ) -> NegotiationResult:
        recommended = self._recommended_salary(minimum_salary, inp.margin_pct)
        aggressive = self._recommended_salary(minimum_salary, inp.aggressive_margin_pct)

        return NegotiationResult(
            base_result=base_result,
            minimum_monthly_salary=minimum_salary,
            recommended_monthly_salary=recommended,
            aggressive_monthly_salary=aggressive,
            minimum_annual_salary=minimum_salary * Decimal(12),
            recommended_annual_salary=recommended * Decimal(12),
            aggressive_annual_salary=aggressive * Decimal(12),
            base_effective_monthly=base_result.effective_monthly,
            target_at_minimum_effective_monthly=target_at_min.effective_monthly,
            iterations_used=iterations,
            is_already_better=is_already_better,
        )


# Resolve forward reference
import app.models.offer  # noqa: E402  (intentional late import)
