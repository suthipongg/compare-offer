"""
Benefit domain models.

Defines the Benefit value object and supporting enumerations used throughout
the benefit engine, calculation engine, and offer model.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class BenefitCategory(str, Enum):
    """Canonical benefit category identifiers.

    String values match the ``id`` keys defined in ``config/benefits.yaml``.
    Using ``str`` as a mixin lets the enum serialize cleanly to JSON/YAML.
    """

    TRAVEL = "travel"
    FOOD = "food"
    PARKING = "parking"
    INTERNET = "internet"
    PHONE = "phone"
    FUEL = "fuel"
    LEARNING = "learning"
    GYM = "gym"
    HEALTH = "health"
    DENTAL = "dental"
    VISION = "vision"
    LIFE_INSURANCE = "life_insurance"
    LAPTOP = "laptop"
    REMOTE_WORK = "remote_work"
    HYBRID = "hybrid"
    STOCK_OPTION = "stock_option"
    SIGNING_BONUS = "signing_bonus"
    RETENTION_BONUS = "retention_bonus"
    OTHER = "other"


@dataclass(frozen=True)
class Benefit:
    """Immutable value object representing a single employee benefit.

    All monetary values are stored as ``Decimal`` to guarantee precision in
    financial calculations (avoids IEEE-754 float rounding errors).

    Attributes:
        name: Human-readable benefit name (e.g. "Meal Allowance").
        category: Canonical :class:`BenefitCategory` enum value.
        monthly_value: Monetary value received per month in THB.
        taxable: Whether this benefit contributes to taxable income.
        description: Optional free-text description for reports.
        annual_override: When provided, the annual value is taken directly
            from this field instead of being derived as ``monthly_value * 12``.
            Useful for one-time benefits like signing bonus.
    """

    name: str
    category: BenefitCategory
    monthly_value: Decimal
    taxable: bool
    description: str = ""
    annual_override: Decimal | None = None

    def __post_init__(self) -> None:
        if self.monthly_value < Decimal(0):
            raise ValueError(
                f"Benefit '{self.name}' monthly_value must be >= 0, "
                f"got {self.monthly_value}"
            )
        if self.annual_override is not None and self.annual_override < Decimal(0):
            raise ValueError(
                f"Benefit '{self.name}' annual_override must be >= 0, "
                f"got {self.annual_override}"
            )

    @property
    def annual_value(self) -> Decimal:
        """Annualised benefit value in THB.

        Returns ``annual_override`` when explicitly set, otherwise computes
        ``monthly_value * 12``.
        """
        if self.annual_override is not None:
            return self.annual_override
        return self.monthly_value * Decimal(12)


@dataclass(frozen=True)
class BenefitSummary:
    """Aggregated benefit valuation result for a single offer.

    Produced by :class:`~app.engines.benefit_engine.BenefitEngine`.

    Attributes:
        benefits: All benefits included in the offer.
        total_monthly: Sum of all monthly benefit values.
        total_annual: Sum of all annual benefit values.
        taxable_annual: Portion of annual value that is taxable.
        non_taxable_annual: Portion of annual value that is non-taxable.
    """

    benefits: tuple[Benefit, ...] = field(default_factory=tuple)
    total_monthly: Decimal = Decimal(0)
    total_annual: Decimal = Decimal(0)
    taxable_annual: Decimal = Decimal(0)
    non_taxable_annual: Decimal = Decimal(0)

    @property
    def taxable_benefits(self) -> list[Benefit]:
        """Return only benefits that are taxable."""
        return [b for b in self.benefits if b.taxable]

    @property
    def non_taxable_benefits(self) -> list[Benefit]:
        """Return only benefits that are non-taxable."""
        return [b for b in self.benefits if not b.taxable]
