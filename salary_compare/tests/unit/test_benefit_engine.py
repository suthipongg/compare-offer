"""
Unit tests for the Benefit Engine and Benefit models.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.benefits.valuator import BenefitEngine
from app.models.benefit import Benefit, BenefitCategory


def _make_benefit(
    name: str,
    category: BenefitCategory,
    monthly: float,
    taxable: bool,
    annual_override: float | None = None,
) -> Benefit:
    return Benefit(
        name=name,
        category=category,
        monthly_value=Decimal(str(monthly)),
        taxable=taxable,
        annual_override=Decimal(str(annual_override)) if annual_override is not None else None,
    )


@pytest.fixture
def engine() -> BenefitEngine:
    return BenefitEngine()


class TestBenefitModel:
    def test_annual_value_defaults_to_12x_monthly(self) -> None:
        b = _make_benefit("Meal", BenefitCategory.FOOD, 2000, False)
        assert b.annual_value == Decimal("24000")

    def test_annual_override_takes_priority(self) -> None:
        b = _make_benefit("Signing Bonus", BenefitCategory.SIGNING_BONUS, 0, True, 100000)
        assert b.annual_value == Decimal("100000")

    def test_negative_monthly_value_raises(self) -> None:
        with pytest.raises(ValueError, match="monthly_value must be >= 0"):
            _make_benefit("Bad", BenefitCategory.OTHER, -100, False)

    def test_negative_annual_override_raises(self) -> None:
        with pytest.raises(ValueError, match="annual_override must be >= 0"):
            Benefit(
                name="Bad",
                category=BenefitCategory.OTHER,
                monthly_value=Decimal(0),
                taxable=False,
                annual_override=Decimal("-500"),
            )


class TestBenefitEngine:
    def test_empty_benefits_returns_zero_summary(self, engine: BenefitEngine) -> None:
        summary = engine.valuate([])
        assert summary.total_monthly == Decimal(0)
        assert summary.total_annual == Decimal(0)
        assert summary.taxable_annual == Decimal(0)
        assert summary.non_taxable_annual == Decimal(0)

    def test_single_non_taxable_benefit(self, engine: BenefitEngine) -> None:
        benefits = [_make_benefit("Internet", BenefitCategory.INTERNET, 500, False)]
        summary = engine.valuate(benefits)
        assert summary.total_monthly == Decimal("500")
        assert summary.total_annual == Decimal("6000")
        assert summary.taxable_annual == Decimal(0)
        assert summary.non_taxable_annual == Decimal("6000")

    def test_single_taxable_benefit(self, engine: BenefitEngine) -> None:
        benefits = [_make_benefit("Stock Vest", BenefitCategory.STOCK_OPTION, 10000, True)]
        summary = engine.valuate(benefits)
        assert summary.taxable_annual == Decimal("120000")
        assert summary.non_taxable_annual == Decimal(0)

    def test_mixed_taxable_non_taxable(self, engine: BenefitEngine) -> None:
        benefits = [
            _make_benefit("Meal", BenefitCategory.FOOD, 2000, False),
            _make_benefit("Phone", BenefitCategory.PHONE, 500, False),
            _make_benefit("Signing Bonus", BenefitCategory.SIGNING_BONUS, 0, True, 50000),
        ]
        summary = engine.valuate(benefits)
        assert summary.non_taxable_annual == Decimal("30000")  # (2000+500)*12
        assert summary.taxable_annual == Decimal("50000")
        assert summary.total_annual == Decimal("80000")

    def test_total_monthly_sums_all_benefits(self, engine: BenefitEngine) -> None:
        benefits = [
            _make_benefit("Meal", BenefitCategory.FOOD, 2000, False),
            _make_benefit("Travel", BenefitCategory.TRAVEL, 1500, False),
            _make_benefit("Gym", BenefitCategory.GYM, 500, False),
        ]
        summary = engine.valuate(benefits)
        assert summary.total_monthly == Decimal("4000")

    def test_benefit_summary_taxable_list(self, engine: BenefitEngine) -> None:
        benefits = [
            _make_benefit("Meal", BenefitCategory.FOOD, 2000, False),
            _make_benefit("Signing", BenefitCategory.SIGNING_BONUS, 0, True, 50000),
        ]
        summary = engine.valuate(benefits)
        assert len(summary.taxable_benefits) == 1
        assert len(summary.non_taxable_benefits) == 1

    def test_annual_total_equals_taxable_plus_non_taxable(
        self, engine: BenefitEngine
    ) -> None:
        benefits = [
            _make_benefit("Health", BenefitCategory.HEALTH, 1500, False),
            _make_benefit("ESOP", BenefitCategory.STOCK_OPTION, 5000, True),
        ]
        summary = engine.valuate(benefits)
        assert summary.total_annual == summary.taxable_annual + summary.non_taxable_annual
