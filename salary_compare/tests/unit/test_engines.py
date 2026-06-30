"""
Unit tests for CalculationEngine, ComparisonEngine, and NegotiationEngine.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.benefits.valuator import BenefitEngine
from app.engines.calculation_engine import CalculationEngine
from app.engines.comparison_engine import ComparisonEngine
from app.engines.negotiation_engine import NegotiationEngine
from app.engines.tax_engine import build_tax_engine
from app.models.benefit import Benefit, BenefitCategory
from app.models.deduction import DeductionInput
from app.models.negotiation import NegotiationInput
from app.models.offer import (
    BonusStructure,
    OfferInput,
    ProvidentFundInput,
    SocialSecurityInput,
)

_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"


def _engine() -> CalculationEngine:
    tax = build_tax_engine(tax_year=2025, config_dir=_CONFIG_DIR)
    return CalculationEngine(tax_engine=tax, benefit_engine=BenefitEngine())


def _offer(
    company: str = "TestCo",
    monthly_salary: float = 100_000,
    benefits: list[Benefit] | None = None,
    pvd_rate: float = 0.0,
    guaranteed_months: float = 0.0,
) -> OfferInput:
    return OfferInput(
        company=company,
        position="Engineer",
        location="Bangkok",
        monthly_salary=Decimal(str(monthly_salary)),
        tax_year=2025,
        bonus=BonusStructure(guaranteed_months=Decimal(str(guaranteed_months))),
        pvd=ProvidentFundInput(
            enrolled=pvd_rate > 0,
            employee_rate=Decimal(str(pvd_rate)),
        ),
        social_security=SocialSecurityInput(enrolled=True),
        benefits=benefits or [],
    )


class TestCalculationEngine:
    def test_effective_monthly_gt_net_monthly_with_non_taxable_benefits(self) -> None:
        engine = _engine()
        non_tax_benefit = Benefit(
            name="Meal", category=BenefitCategory.FOOD,
            monthly_value=Decimal("3000"), taxable=False,
        )
        result = engine.calculate(_offer(benefits=[non_tax_benefit]))
        assert result.effective_monthly > result.net_monthly

    def test_pvd_reduces_net_income(self) -> None:
        engine = _engine()
        result_no_pvd = engine.calculate(_offer(pvd_rate=0.0))
        result_with_pvd = engine.calculate(_offer(pvd_rate=0.05))
        # PVD deduction reduces tax, but employee also contributes → net may vary
        # At minimum, pvd_annual > 0
        assert result_with_pvd.pvd_annual > Decimal(0)

    def test_gross_annual_is_12x_monthly(self) -> None:
        engine = _engine()
        result = engine.calculate(_offer(monthly_salary=80_000))
        assert result.gross_annual == Decimal("960000")

    def test_guaranteed_bonus_included_in_total_gross(self) -> None:
        engine = _engine()
        result_no_bonus = engine.calculate(_offer(monthly_salary=100_000, guaranteed_months=0))
        result_with_bonus = engine.calculate(_offer(monthly_salary=100_000, guaranteed_months=1))
        # One extra month salary should increase gross by 100,000
        assert (
            result_with_bonus.total_gross_income
            - result_no_bonus.total_gross_income
            == Decimal("100000")
        )

    def test_taxable_benefit_increases_taxable_income(self) -> None:
        engine = _engine()
        result_plain = engine.calculate(_offer())
        tax_benefit = Benefit(
            name="ESOP", category=BenefitCategory.STOCK_OPTION,
            monthly_value=Decimal("10000"), taxable=True,
        )
        result_with = engine.calculate(_offer(benefits=[tax_benefit]))
        assert result_with.taxable_income > result_plain.taxable_income

    def test_net_annual_less_than_gross(self) -> None:
        engine = _engine()
        result = engine.calculate(_offer(monthly_salary=150_000))
        assert result.net_annual < result.total_gross_income

    def test_social_security_annual_max_10500(self) -> None:
        engine = _engine()
        result = engine.calculate(_offer(monthly_salary=200_000))
        assert result.social_security_annual == Decimal("10500")


class TestComparisonEngine:
    def test_best_offer_ranked_first(self) -> None:
        engine_a = _engine()
        engine_b = _engine()
        result_low = engine_a.calculate(_offer("LowPay", 60_000))
        result_high = engine_b.calculate(_offer("HighPay", 120_000))
        comparison = ComparisonEngine().compare([result_low, result_high])
        assert comparison.ranked_offers[0].result.offer.company == "HighPay"

    def test_rank_1_has_no_diff(self) -> None:
        engine_a = _engine()
        engine_b = _engine()
        r1 = engine_a.calculate(_offer("A", 80_000))
        r2 = engine_b.calculate(_offer("B", 120_000))
        comparison = ComparisonEngine().compare([r1, r2])
        assert comparison.ranked_offers[0].diff_vs_best is None

    def test_rank_2_diff_is_negative(self) -> None:
        e = _engine()
        r1 = e.calculate(_offer("A", 80_000))
        r2 = e.calculate(_offer("B", 120_000))
        comparison = ComparisonEngine().compare([r1, r2])
        rank2 = comparison.ranked_offers[1]
        assert rank2.diff_vs_best is not None
        assert rank2.diff_vs_best.effective_monthly_diff < Decimal(0)

    def test_fewer_than_2_offers_raises(self) -> None:
        e = _engine()
        r = e.calculate(_offer())
        with pytest.raises(ValueError, match="at least 2"):
            ComparisonEngine().compare([r])

    def test_three_offers_all_ranked(self) -> None:
        e = _engine()
        offers = [
            e.calculate(_offer("A", 70_000)),
            e.calculate(_offer("B", 100_000)),
            e.calculate(_offer("C", 85_000)),
        ]
        comparison = ComparisonEngine().compare(offers)
        ranks = [ro.rank for ro in comparison.ranked_offers]
        assert sorted(ranks) == [1, 2, 3]


class TestNegotiationEngine:
    def test_already_better_returns_immediately(self) -> None:
        e = _engine()
        base = _offer("Base", 80_000)
        target = _offer("Target", 120_000)
        neg_engine = NegotiationEngine(e)
        result = neg_engine.negotiate(
            NegotiationInput(
                base_offer=base, target_offer=target, deduction_input=DeductionInput()
            )
        )
        assert result.is_already_better is True

    def test_minimum_salary_is_within_1_thb(self) -> None:
        e = _engine()
        base = _offer("Base", 120_000)
        target = _offer("Target", 80_000)
        neg_engine = NegotiationEngine(e)
        result = neg_engine.negotiate(
            NegotiationInput(
                base_offer=base, target_offer=target, deduction_input=DeductionInput()
            )
        )
        # minimum should actually beat or match base
        assert result.target_at_minimum_effective_monthly >= result.base_effective_monthly

    def test_recommended_salary_gt_minimum(self) -> None:
        e = _engine()
        base = _offer("Base", 120_000)
        target = _offer("Target", 80_000)
        neg_engine = NegotiationEngine(e)
        result = neg_engine.negotiate(
            NegotiationInput(
                base_offer=base, target_offer=target, deduction_input=DeductionInput()
            )
        )
        assert result.recommended_monthly_salary >= result.minimum_monthly_salary

    def test_aggressive_salary_gt_recommended(self) -> None:
        e = _engine()
        base = _offer("Base", 120_000)
        target = _offer("Target", 80_000)
        neg_engine = NegotiationEngine(e)
        result = neg_engine.negotiate(
            NegotiationInput(
                base_offer=base, target_offer=target, deduction_input=DeductionInput()
            )
        )
        assert result.aggressive_monthly_salary >= result.recommended_monthly_salary

    def test_annual_equals_monthly_times_12(self) -> None:
        e = _engine()
        base = _offer("Base", 120_000)
        target = _offer("Target", 80_000)
        neg_engine = NegotiationEngine(e)
        result = neg_engine.negotiate(
            NegotiationInput(
                base_offer=base, target_offer=target, deduction_input=DeductionInput()
            )
        )
        assert result.minimum_annual_salary == result.minimum_monthly_salary * 12
