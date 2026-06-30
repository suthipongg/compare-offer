"""
Tax domain models.

Data structures that represent the configuration (brackets, deduction rules)
and computation results of the tax engine. These are pure data containers —
they carry no calculation logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


# ── Configuration models (loaded from YAML) ───────────────────────────────────


@dataclass(frozen=True)
class TaxBracket:
    """A single progressive tax bracket.

    Attributes:
        min_income: Lower bound of this bracket (inclusive), in THB.
        max_income: Upper bound of this bracket (inclusive), in THB.
            ``None`` means "no upper limit" (top bracket).
        rate: Marginal tax rate for income within this bracket (0.0 – 1.0).
        description: Human-readable label (e.g. "25%").
    """

    min_income: Decimal
    max_income: Decimal | None
    rate: Decimal
    description: str = ""

    def __post_init__(self) -> None:
        if self.rate < Decimal(0) or self.rate > Decimal(1):
            raise ValueError(
                f"Tax rate must be between 0 and 1, got {self.rate}"
            )
        if self.max_income is not None and self.max_income < self.min_income:
            raise ValueError(
                f"max_income ({self.max_income}) must be >= min_income ({self.min_income})"
            )

    def contains(self, income: Decimal) -> bool:
        """Return True if ``income`` falls within this bracket."""
        if income < self.min_income:
            return False
        if self.max_income is None:
            return True
        return income <= self.max_income

    def taxable_amount(self, net_income: Decimal) -> Decimal:
        """Compute the portion of ``net_income`` that falls within this bracket.

        Args:
            net_income: Total net (post-deduction) income to evaluate.

        Returns:
            Amount in THB subject to this bracket's marginal rate.
            Returns 0 if ``net_income`` is entirely below this bracket.
        """
        if net_income <= self.min_income:
            return Decimal(0)
        lower = self.min_income
        upper = self.max_income if self.max_income is not None else net_income
        return min(net_income, upper) - lower


@dataclass(frozen=True)
class DeductionLimits:
    """Deduction limits for a specific tax year.

    All amounts in THB. ``None`` means uncapped or not applicable.
    """

    employment_expense_rate: Decimal        # e.g. Decimal("0.50")
    employment_expense_max: Decimal         # e.g. 100_000

    personal_allowance: Decimal             # fixed 60,000
    spouse_allowance: Decimal               # fixed 60,000

    child_amount_per_child: Decimal         # 30,000
    child_education_bonus_per_child: Decimal  # 2,000

    parent_amount_per_parent: Decimal       # 30,000
    max_parents: int                        # 4

    disabled_person_amount: Decimal         # 60,000

    pvd_max_rate: Decimal                   # 0.15
    pvd_max_amount: Decimal                 # 500,000

    ssf_max_rate: Decimal                   # 0.30
    ssf_max_amount: Decimal                 # 200,000

    rmf_max_rate: Decimal                   # 0.30
    rmf_max_amount: Decimal                 # 500,000
    retirement_combined_max: Decimal        # 500,000 (PVD+SSF+RMF+GPF)

    life_insurance_max: Decimal             # 100,000
    health_insurance_max: Decimal           # 25,000
    parent_health_insurance_max: Decimal    # 15,000

    mortgage_interest_max: Decimal          # 100,000

    donation_rate: Decimal                  # 2.0 (2x actual)
    donation_max_rate_of_net: Decimal       # 0.10

    political_donation_max: Decimal         # 10,000

    easy_e_receipt_max: Decimal = Decimal(0)  # year-specific stimulus


@dataclass(frozen=True)
class TaxYearConfig:
    """Complete tax configuration for a single tax year.

    Loaded from ``config/tax/thailand_YYYY.yaml``.

    Attributes:
        tax_year: Calendar year (e.g. 2024).
        country: ISO 3166-1 alpha-2 country code (e.g. "TH").
        currency: ISO 4217 currency code (e.g. "THB").
        brackets: Ordered list of progressive tax brackets (low → high).
        deduction_limits: Limit values for all deduction types.
    """

    tax_year: int
    country: str
    currency: str
    brackets: tuple[TaxBracket, ...]
    deduction_limits: DeductionLimits


# ── Computation result models ─────────────────────────────────────────────────


@dataclass(frozen=True)
class BracketTaxDetail:
    """Tax contribution from a single bracket for reporting purposes.

    Attributes:
        bracket: The bracket that produced this contribution.
        taxable_in_bracket: Amount of income taxed at this bracket's rate.
        tax_amount: Actual tax owed for this bracket.
    """

    bracket: TaxBracket
    taxable_in_bracket: Decimal
    tax_amount: Decimal


@dataclass(frozen=True)
class DeductionResult:
    """Detailed breakdown of every deduction applied.

    All amounts in THB. Fields default to 0 when not claimed.
    """

    employment_expense: Decimal = Decimal(0)
    personal_allowance: Decimal = Decimal(0)
    spouse_allowance: Decimal = Decimal(0)
    child_allowance: Decimal = Decimal(0)
    parent_allowance: Decimal = Decimal(0)
    disabled_person_allowance: Decimal = Decimal(0)
    provident_fund: Decimal = Decimal(0)
    ssf: Decimal = Decimal(0)
    rmf: Decimal = Decimal(0)
    government_pension_fund: Decimal = Decimal(0)
    life_insurance: Decimal = Decimal(0)
    health_insurance: Decimal = Decimal(0)
    parent_health_insurance: Decimal = Decimal(0)
    social_security: Decimal = Decimal(0)
    mortgage_interest: Decimal = Decimal(0)
    donation: Decimal = Decimal(0)
    political_donation: Decimal = Decimal(0)
    easy_e_receipt: Decimal = Decimal(0)

    @property
    def total(self) -> Decimal:
        """Sum of all individual deduction amounts."""
        return (
            self.employment_expense
            + self.personal_allowance
            + self.spouse_allowance
            + self.child_allowance
            + self.parent_allowance
            + self.disabled_person_allowance
            + self.provident_fund
            + self.ssf
            + self.rmf
            + self.government_pension_fund
            + self.life_insurance
            + self.health_insurance
            + self.parent_health_insurance
            + self.social_security
            + self.mortgage_interest
            + self.donation
            + self.political_donation
            + self.easy_e_receipt
        )


@dataclass(frozen=True)
class TaxResult:
    """Complete tax computation result for a single income scenario.

    Attributes:
        gross_annual_income: Total assessable income before deductions.
        deduction_result: Itemised deductions applied.
        net_taxable_income: Income after all deductions; floor is 0.
        bracket_details: Per-bracket tax breakdown for transparency.
        total_tax: Final income tax owed in THB.
        effective_rate: ``total_tax / gross_annual_income`` (0.0 – 1.0).
        social_security_annual: Social security contribution (separate line).
    """

    gross_annual_income: Decimal
    deduction_result: DeductionResult
    net_taxable_income: Decimal
    bracket_details: tuple[BracketTaxDetail, ...]
    total_tax: Decimal
    effective_rate: Decimal
    social_security_annual: Decimal

    @property
    def total_deductions(self) -> Decimal:
        """Convenience accessor for total deductions."""
        return self.deduction_result.total
