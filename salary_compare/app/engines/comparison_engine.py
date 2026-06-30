"""
Comparison engine.

Ranks multiple offer results by effective monthly income and computes
per-offer diffs against the best offer.  Supports 2..N offers.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from app.models.comparison import ComparisonResult, OfferDiff, RankedOffer
from app.models.offer import OfferResult

logger = logging.getLogger(__name__)


class ComparisonEngine:
    """Ranks and compares multiple computed offer results.

    Usage::

        engine = ComparisonEngine()
        result = engine.compare([result_a, result_b, result_c])
    """

    def compare(self, offer_results: list[OfferResult]) -> ComparisonResult:
        """Rank offers and compute diffs versus the best offer.

        Args:
            offer_results: List of fully computed offer results.
                Must contain at least 2 entries.

        Returns:
            :class:`~app.models.comparison.ComparisonResult` with offers
            sorted best-to-worst by effective monthly income.

        Raises:
            ValueError: When fewer than 2 offers are provided.
        """
        if len(offer_results) < 2:
            raise ValueError(
                f"Comparison requires at least 2 offers, got {len(offer_results)}."
            )

        sorted_results = sorted(
            offer_results,
            key=lambda r: r.effective_monthly,
            reverse=True,  # highest effective monthly first
        )

        best = sorted_results[0]
        ranked: list[RankedOffer] = []

        for rank, result in enumerate(sorted_results, start=1):
            diff = self._compute_diff(baseline=best, target=result) if rank > 1 else None
            ranked.append(RankedOffer(rank=rank, result=result, diff_vs_best=diff))

        comparison = ComparisonResult(ranked_offers=tuple(ranked))

        logger.info(
            "ComparisonEngine: ranked %d offers; best=%s (eff_monthly=%.2f)",
            len(ranked),
            best.offer.company,
            float(best.effective_monthly),
        )
        return comparison

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _compute_diff(baseline: OfferResult, target: OfferResult) -> OfferDiff:
        """Compute signed differences: target minus baseline.

        Positive values mean ``target`` is better than ``baseline``.
        """
        eff_monthly_diff = target.effective_monthly - baseline.effective_monthly
        pct = (
            (eff_monthly_diff / baseline.effective_monthly * Decimal(100)).quantize(
                Decimal("0.01")
            )
            if baseline.effective_monthly != Decimal(0)
            else Decimal(0)
        )
        return OfferDiff(
            gross_annual_diff=target.total_gross_income - baseline.total_gross_income,
            net_annual_diff=target.net_annual - baseline.net_annual,
            net_monthly_diff=target.net_monthly - baseline.net_monthly,
            effective_annual_diff=target.effective_annual - baseline.effective_annual,
            effective_monthly_diff=eff_monthly_diff,
            tax_diff=target.tax_result.total_tax - baseline.tax_result.total_tax,
            benefit_value_diff=(
                target.benefit_summary.total_annual
                - baseline.benefit_summary.total_annual
            ),
            effective_monthly_pct=pct,
        )
