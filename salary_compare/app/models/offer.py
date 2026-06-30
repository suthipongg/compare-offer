"""
Offer domain models.

``OfferInput`` is what the user provides. ``OfferResult`` is what the
calculation engine produces. Both are strongly-typed, immutable value objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from app.models.benefit import Benefit, BenefitSummary
from app.models.tax import TaxResult


# ── Supporting enumerations ───────────────────────────────────────────────────


class RemotePolicy(str, Enum):
    """Work location policy for an offer."""

    ON_SITE = "on_site"
    HYBRID = "hybrid"
    FULL_REMOTE = "full_remote"


class BonusType(str, Enum):
    """Classification of bonus payments."""

    GUARANTEED = "guaranteed"
    PERFORMANCE = "performance"
    COMMISSION = "commission"


# ── Input model ───────────────────────────────────────────────────────────────


@dataclass
class BonusStructure:
    """Captures all bonus components of an offer.

    Attributes:
        guaranteed_months: Number of guaranteed salary months as bonus
            (e.g. 1.0 = one month's salary).
        performance_min_months: Minimum performance bonus in salary months.
        performance_max_months: Maximum performance bonus in salary months.
        commission_annual: Fixed annual commission in THB (if applicable).
        signing_bonus: One-time signing bonus in THB.
        retention_bonus: Conditional retention payment in THB.
    """

    guaranteed_months: Decimal = Decimal(0)
    performance_min_months: Decimal = Decimal(0)
    performance_max_months: Decimal = Decimal(0)
    commission_annual: Decimal = Decimal(0)
    signing_bonus: Decimal = Decimal(0)
    retention_bonus: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if self.guaranteed_months < Decimal(0):
            raise ValueError("guaranteed_months must be >= 0")
        if self.performance_min_months < Decimal(0):
            raise ValueError("performance_min_months must be >= 0")
        if self.performance_max_months < self.performance_min_months:
            raise ValueError(
                "performance_max_months must be >= performance_min_months"
            )
        if self.commission_annual < Decimal(0):
            raise ValueError("commission_annual must be >= 0")

    @property
    def expected_annual_bonus(self) -> Decimal:
        """Midpoint of performance bonus range used for calculation.

        Guaranteed bonus is excluded here; it is counted separately.
        """
        midpoint = (self.performance_min_months + self.performance_max_months) / Decimal(2)
        return midpoint  # returned as months — engine multiplies by salary

    @property
    def total_one_time(self) -> Decimal:
        """One-time payments: signing + retention (not recurring)."""
        return self.signing_bonus + self.retention_bonus


@dataclass
class SocialSecurityInput:
    """Parameters for Social Security Fund contribution.

    Attributes:
        enrolled: Whether the employee is enrolled in SSF.
        contribution_rate: Employee contribution rate (default 5%).
    """

    enrolled: bool = True
    contribution_rate: Decimal = Decimal("0.05")


@dataclass
class ProvidentFundInput:
    """Parameters for Provident Fund (PVD).

    Attributes:
        enrolled: Whether the offer includes PVD.
        employee_rate: Employee contribution as % of salary (e.g. 0.05 = 5%).
        employer_rate: Employer matching rate (informational).
    """

    enrolled: bool = False
    employee_rate: Decimal = Decimal(0)
    employer_rate: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if not (Decimal(0) <= self.employee_rate <= Decimal("0.15")):
            raise ValueError(
                f"employee_rate must be between 0 and 0.15, got {self.employee_rate}"
            )
        if self.employer_rate < Decimal(0):
            raise ValueError("employer_rate must be >= 0")


@dataclass
class StockOption:
    """Stock option or ESOP grant details.

    Attributes:
        has_options: Whether stock options are part of the offer.
        estimated_annual_value: Estimated annual value in THB (user estimate).
        vesting_years: Vesting period in years.
        cliff_years: Cliff period before any vesting begins.
        description: Optional notes.
    """

    has_options: bool = False
    estimated_annual_value: Decimal = Decimal(0)
    vesting_years: int = 4
    cliff_years: int = 1
    description: str = ""


@dataclass
class LeavePackage:
    """Annual leave entitlement.

    Attributes:
        annual_leave_days: Paid annual leave days per year.
        sick_leave_days: Paid sick leave days per year.
        personal_leave_days: Personal/business leave days.
    """

    annual_leave_days: int = 0
    sick_leave_days: int = 0
    personal_leave_days: int = 0

    @property
    def total_days(self) -> int:
        """Total paid leave days."""
        return self.annual_leave_days + self.sick_leave_days + self.personal_leave_days


@dataclass
class OfferInput:
    """Complete user-provided job offer data.

    This is the primary input to the calculation engine.  Every field is
    strongly typed.  Optional fields default to neutral/zero values so callers
    only need to supply what is relevant.

    Attributes:
        company: Company name.
        position: Job title / position.
        location: City or office location.
        monthly_salary: Base monthly salary in THB.
        tax_year: Tax year to use for PIT calculation (e.g. 2025).
        bonus: Full bonus structure.
        ot_monthly: Average monthly overtime pay in THB.
        annual_raise_rate: Expected annual salary increase rate (0.0 – 1.0).
        pvd: Provident Fund parameters.
        social_security: Social Security parameters.
        benefits: List of individual benefits included in the offer.
        stock: Stock option grant details.
        leave: Leave package.
        remote_policy: Work location policy.
        notes: Free-text notes.
    """

    company: str
    position: str
    location: str
    monthly_salary: Decimal
    tax_year: int

    bonus: BonusStructure = field(default_factory=BonusStructure)
    ot_monthly: Decimal = Decimal(0)
    annual_raise_rate: Decimal = Decimal(0)

    pvd: ProvidentFundInput = field(default_factory=ProvidentFundInput)
    social_security: SocialSecurityInput = field(default_factory=SocialSecurityInput)

    benefits: list[Benefit] = field(default_factory=list)
    stock: StockOption = field(default_factory=StockOption)
    leave: LeavePackage = field(default_factory=LeavePackage)
    remote_policy: RemotePolicy = RemotePolicy.ON_SITE
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.company.strip():
            raise ValueError("company name must not be empty")
        if not self.position.strip():
            raise ValueError("position must not be empty")
        if self.monthly_salary <= Decimal(0):
            raise ValueError(
                f"monthly_salary must be > 0, got {self.monthly_salary}"
            )
        if self.ot_monthly < Decimal(0):
            raise ValueError("ot_monthly must be >= 0")
        if not (Decimal(0) <= self.annual_raise_rate <= Decimal(1)):
            raise ValueError(
                f"annual_raise_rate must be between 0 and 1, got {self.annual_raise_rate}"
            )

    @property
    def gross_monthly(self) -> Decimal:
        """Base monthly salary (before bonus/OT)."""
        return self.monthly_salary

    @property
    def gross_annual_base(self) -> Decimal:
        """Annual base salary only (12 months, no bonus)."""
        return self.monthly_salary * Decimal(12)


# ── Result model ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class OfferResult:
    """Fully computed financial breakdown of a single job offer.

    Produced by :class:`~app.engines.calculation_engine.CalculationEngine`.
    All monetary values in THB.

    Attributes:
        offer: The original input offer.
        gross_monthly: Base monthly salary.
        gross_annual: Annual base salary (12 months).
        total_gross_income: All income sources (salary + bonus + OT + guaranteed).
        taxable_income: ``total_gross_income`` plus taxable benefits minus
            non-taxable deductions (before PIT-specific deductions).
        tax_result: Full PIT computation result.
        social_security_annual: Employee SS contribution.
        pvd_annual: Employee PVD contribution.
        benefit_summary: Aggregated benefit valuation.
        net_annual: Take-home after tax, SS, PVD.
        net_monthly: ``net_annual / 12``.
        effective_annual: Net income plus non-taxable benefit value.
        effective_monthly: ``effective_annual / 12``.
    """

    offer: OfferInput
    gross_monthly: Decimal
    gross_annual: Decimal
    total_gross_income: Decimal
    taxable_income: Decimal
    tax_result: TaxResult
    social_security_annual: Decimal
    pvd_annual: Decimal
    benefit_summary: BenefitSummary
    net_annual: Decimal
    net_monthly: Decimal
    effective_annual: Decimal
    effective_monthly: Decimal
