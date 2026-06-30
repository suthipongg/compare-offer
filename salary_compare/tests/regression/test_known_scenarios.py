"""
Regression tests.

Known salary scenarios with manually verified expected values.
These guard against arithmetic regressions if the engine changes.

Values computed against กรมสรรพากร (Revenue Department) online calculator.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.engines.calculation_engine import CalculationEngine
from app.engines.tax_engine import build_tax_engine
from app.models.deduction import DeductionInput
from app.models.offer import OfferInput, SocialSecurityInput

_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"


def _simple_offer(monthly_salary: float, tax_year: int = 2025) -> OfferInput:
    return OfferInput(
        company="TestCo",
        position="Engineer",
        location="Bangkok",
        monthly_salary=Decimal(str(monthly_salary)),
        tax_year=tax_year,
        social_security=SocialSecurityInput(enrolled=True),
    )


@pytest.fixture
def engine_2025() -> CalculationEngine:
    tax = build_tax_engine(tax_year=2025, config_dir=_CONFIG_DIR)
    from app.benefits.valuator import BenefitEngine
    return CalculationEngine(tax_engine=tax, benefit_engine=BenefitEngine())


class TestKnownTaxScenarios:
    """Known-value regression tests for Thai PIT.

    Scenario: Single taxpayer, no extra deductions, SS enrolled.

    Gross annual income = salary × 12
    Employment deduction = min(50% × gross, 100,000)
    Personal deduction = 60,000
    SS deduction = 9,000 (capped)
    Net = gross - above
    Tax = progressive brackets on net.
    """

    def test_50k_monthly_no_extra_deductions(
        self, engine_2025: CalculationEngine
    ) -> None:
        """50,000 THB/month salary — basic single taxpayer."""
        offer = _simple_offer(50_000)
        deduction = DeductionInput()
        result = engine_2025.calculate(offer, deduction)

        gross = Decimal("600000")
        emp_exp = Decimal("100000")   # 50% capped
        personal = Decimal("60000")
        ss = Decimal("10500")
        net = gross - emp_exp - personal - ss  # 429,500

        # Bracket tax:
        # 0-150k   0%  = 0
        # 150k-300k 5% = 7,500
        # 300k-429.5k 10% = 12,950
        expected_tax = Decimal("20450")

        assert result.tax_result.net_taxable_income == net
        assert float(result.tax_result.total_tax) == pytest.approx(
            float(expected_tax), abs=1.0
        )

    def test_100k_monthly_no_extra_deductions(
        self, engine_2025: CalculationEngine
    ) -> None:
        """100,000 THB/month — mid-senior income level."""
        offer = _simple_offer(100_000)
        deduction = DeductionInput()
        result = engine_2025.calculate(offer, deduction)

        gross = Decimal("1200000")
        emp_exp = Decimal("100000")
        personal = Decimal("60000")
        ss = Decimal("10500")
        net = gross - emp_exp - personal - ss  # 1,029,500

        # Bracket tax:
        # 0-150k   0%  = 0
        # 150k-300k 5% = 7,500
        # 300k-500k 10% = 20,000
        # 500k-750k 15% = 37,500
        # 750k-1M  20% = 50,000
        # 1M-1.0295M 25% = 7,375
        expected_tax = Decimal("122375")

        assert result.tax_result.net_taxable_income == net
        assert float(result.tax_result.total_tax) == pytest.approx(
            float(expected_tax), abs=1.0
        )

    def test_net_is_positive_for_any_valid_salary(
        self, engine_2025: CalculationEngine
    ) -> None:
        for monthly in [25_000, 50_000, 100_000, 200_000, 500_000]:
            result = engine_2025.calculate(_simple_offer(monthly), DeductionInput())
            assert result.net_annual > Decimal(0), (
                f"Expected positive net for {monthly}/mo"
            )

    def test_effective_rate_never_exceeds_35pct(
        self, engine_2025: CalculationEngine
    ) -> None:
        result = engine_2025.calculate(_simple_offer(5_000_000), DeductionInput())
        assert result.tax_result.effective_rate <= Decimal("0.35")
