"""
Unit tests for the Thailand Tax Engine.

Tests cover:
- Tax bracket computation
- Deduction calculation
- Social Security contribution
- Edge cases (zero income, max brackets, combined limits)
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.config.loader import load_tax_config
from app.engines.tax_engine import TaxEngine, build_tax_engine
from app.models.deduction import DeductionInput
from app.models.offer import SocialSecurityInput

# Point at the real config directory
_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"


@pytest.fixture
def tax_engine_2025() -> TaxEngine:
    return build_tax_engine(tax_year=2025, config_dir=_CONFIG_DIR)


@pytest.fixture
def tax_engine_2024() -> TaxEngine:
    return build_tax_engine(tax_year=2024, config_dir=_CONFIG_DIR)


@pytest.fixture
def base_deduction() -> DeductionInput:
    """Minimal deduction: personal allowance only."""
    return DeductionInput()


class TestTaxBrackets:
    """Test progressive bracket application."""

    def test_zero_income_returns_zero_tax(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result = tax_engine_2025.calculate(Decimal(0), base_deduction)
        assert result.total_tax == Decimal(0)

    def test_exempt_income_no_tax(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        # 150,000 gross → employment expense 75,000 → personal 60,000
        # net = 150,000 - 75,000 - 60,000 = 15,000 → all exempt
        result = tax_engine_2025.calculate(Decimal("150000"), base_deduction)
        assert result.total_tax == Decimal(0)

    def test_first_bracket_5pct(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        # Gross 600,000: employment = 100,000 (capped), personal = 60,000
        # SS ≈ 9,000; net ≈ 600,000 - 100,000 - 60,000 - 9,000 = 431,000
        # Tax: 0-150k @ 0%, 150k-300k @ 5% = 7,500, 300k-431k @ 10% = 13,100
        result = tax_engine_2025.calculate(
            Decimal("600000"),
            base_deduction,
            SocialSecurityInput(enrolled=True),
        )
        assert result.total_tax > Decimal(0)
        assert result.net_taxable_income > Decimal("150000")

    def test_effective_rate_increases_with_income(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result_low = tax_engine_2025.calculate(Decimal("600000"), base_deduction)
        result_high = tax_engine_2025.calculate(Decimal("3000000"), base_deduction)
        assert result_high.effective_rate > result_low.effective_rate

    def test_high_income_uses_35pct_bracket(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result = tax_engine_2025.calculate(Decimal("10000000"), base_deduction)
        # At 10M income, some income should fall in 35% bracket
        bracket_rates = {d.bracket.rate for d in result.bracket_details}
        assert Decimal("0.35") in bracket_rates

    def test_bracket_details_are_non_negative(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result = tax_engine_2025.calculate(Decimal("1500000"), base_deduction)
        for detail in result.bracket_details:
            assert detail.tax_amount >= Decimal(0)
            assert detail.taxable_in_bracket >= Decimal(0)

    def test_total_tax_equals_sum_of_brackets(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result = tax_engine_2025.calculate(Decimal("2000000"), base_deduction)
        bracket_sum = sum(d.tax_amount for d in result.bracket_details)
        assert result.total_tax == bracket_sum


class TestDeductions:
    """Test individual deduction calculations."""

    def test_employment_expense_capped_at_100k(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        deduction = DeductionInput()
        result = tax_engine_2025.calculate(Decimal("5000000"), deduction)
        assert result.deduction_result.employment_expense == Decimal("100000")

    def test_employment_expense_uncapped_below_200k_gross(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        # 50% of 180,000 = 90,000 < 100,000 cap
        deduction = DeductionInput()
        result = tax_engine_2025.calculate(Decimal("180000"), deduction)
        assert result.deduction_result.employment_expense == Decimal("90000")

    def test_spouse_allowance_when_claimed(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        deduction = DeductionInput(has_spouse=True)
        result = tax_engine_2025.calculate(Decimal("1200000"), deduction)
        assert result.deduction_result.spouse_allowance == Decimal("60000")

    def test_spouse_allowance_zero_when_not_claimed(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        deduction = DeductionInput(has_spouse=False)
        result = tax_engine_2025.calculate(Decimal("1200000"), deduction)
        assert result.deduction_result.spouse_allowance == Decimal(0)

    def test_child_allowance_two_children(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        deduction = DeductionInput(num_children=2)
        result = tax_engine_2025.calculate(Decimal("1200000"), deduction)
        assert result.deduction_result.child_allowance == Decimal("60000")

    def test_pvd_deduction_capped_at_15pct(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        # PVD rate 20% but max 15% → effective = 15%
        deduction = DeductionInput(pvd_rate=Decimal("0.20"))
        result = tax_engine_2025.calculate(Decimal("1200000"), deduction)
        pvd = result.deduction_result.provident_fund
        # Should be capped at 15% × 1,200,000 = 180,000
        assert pvd == Decimal("180000")

    def test_pvd_deduction_capped_at_500k_absolute(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        # 15% of 4,000,000 = 600,000 > 500,000 cap
        deduction = DeductionInput(pvd_rate=Decimal("0.15"))
        result = tax_engine_2025.calculate(Decimal("4000000"), deduction)
        assert result.deduction_result.provident_fund == Decimal("500000")

    def test_retirement_combined_cap_applied(
        self, tax_engine_2025: TaxEngine
    ) -> None:
        # PVD 300k + SSF 200k + RMF 200k = 700k → capped at 500k
        deduction = DeductionInput(
            pvd_rate=Decimal("0.15"),  # ~300k at 2M income
            ssf_amount=Decimal("200000"),
            rmf_amount=Decimal("200000"),
        )
        result = tax_engine_2025.calculate(Decimal("2000000"), deduction)
        combined = (
            result.deduction_result.provident_fund
            + result.deduction_result.ssf
            + result.deduction_result.rmf
            + result.deduction_result.government_pension_fund
        )
        assert combined <= Decimal("500000")


class TestSocialSecurity:
    """Test Social Security contribution calculation."""

    def test_ss_capped_at_10500_per_year(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result = tax_engine_2025.calculate(
            Decimal("5000000"),
            base_deduction,
            SocialSecurityInput(enrolled=True),
        )
        assert result.social_security_annual == Decimal("10500")

    def test_ss_zero_when_not_enrolled(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        result = tax_engine_2025.calculate(
            Decimal("1200000"),
            base_deduction,
            SocialSecurityInput(enrolled=False),
        )
        assert result.social_security_annual == Decimal(0)

    def test_ss_proportional_for_low_income(
        self, tax_engine_2025: TaxEngine, base_deduction: DeductionInput
    ) -> None:
        # Monthly salary 10,000 < 15,000 cap → SS = 10,000 × 5% × 12 = 6,000
        result = tax_engine_2025.calculate(
            Decimal("120000"),  # annual = 10,000/month
            base_deduction,
            SocialSecurityInput(enrolled=True),
        )
        assert result.social_security_annual == Decimal("6000")


class TestConfigLoading:
    """Test that config loading works for both supported years."""

    def test_load_2024_config(self) -> None:
        config = load_tax_config(tax_year=2024, config_dir=_CONFIG_DIR)
        assert config.tax_year == 2024
        assert config.country == "TH"
        assert len(config.brackets) == 8

    def test_load_2025_config(self) -> None:
        config = load_tax_config(tax_year=2025, config_dir=_CONFIG_DIR)
        assert config.tax_year == 2025
        assert len(config.brackets) == 8

    def test_unsupported_year_raises(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_tax_config(tax_year=2020, config_dir=_CONFIG_DIR)

    def test_2024_and_2025_same_brackets(self) -> None:
        cfg_2024 = load_tax_config(tax_year=2024, config_dir=_CONFIG_DIR)
        cfg_2025 = load_tax_config(tax_year=2025, config_dir=_CONFIG_DIR)
        # Rates should match (brackets unchanged 2024→2025)
        for b24, b25 in zip(cfg_2024.brackets, cfg_2025.brackets):
            assert b24.rate == b25.rate
