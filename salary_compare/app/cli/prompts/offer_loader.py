"""
Offer loader.

Deserialises a list of raw dicts (from JSON) into typed :class:`~app.models.offer.OfferInput`
objects, including nested models (benefits, bonus, PVD, SS, etc.).
"""

from __future__ import annotations

from decimal import Decimal

from app.models.benefit import Benefit, BenefitCategory
from app.models.offer import (
    BonusStructure,
    LeavePackage,
    OfferInput,
    ProvidentFundInput,
    RemotePolicy,
    SocialSecurityInput,
    StockOption,
)


def load_offers_from_dict(raw: list[dict]) -> list[OfferInput]:
    """Parse a list of raw dicts into :class:`~app.models.offer.OfferInput` objects.

    Args:
        raw: JSON-decoded list of offer dictionaries.

    Returns:
        List of validated :class:`~app.models.offer.OfferInput` instances.

    Raises:
        KeyError: When a required field is missing.
        ValueError: When a value is out of range.
    """
    if not isinstance(raw, list):
        raise ValueError("Offers file must be a JSON array.")
    if len(raw) < 2:
        raise ValueError("At least 2 offers are required for comparison.")
    return [_parse_offer(item) for item in raw]


def _parse_offer(data: dict) -> OfferInput:
    bonus_data = data.get("bonus", {})
    bonus = BonusStructure(
        guaranteed_months=Decimal(str(bonus_data.get("guaranteed_months", 0))),
        performance_min_months=Decimal(str(bonus_data.get("performance_min_months", 0))),
        performance_max_months=Decimal(str(bonus_data.get("performance_max_months", 0))),
        commission_annual=Decimal(str(bonus_data.get("commission_annual", 0))),
        signing_bonus=Decimal(str(bonus_data.get("signing_bonus", 0))),
        retention_bonus=Decimal(str(bonus_data.get("retention_bonus", 0))),
    )

    pvd_data = data.get("pvd", {})
    pvd = ProvidentFundInput(
        enrolled=bool(pvd_data.get("enrolled", False)),
        employee_rate=Decimal(str(pvd_data.get("employee_rate", 0))),
        employer_rate=Decimal(str(pvd_data.get("employer_rate", 0))),
    )

    ss_data = data.get("social_security", {})
    ss = SocialSecurityInput(
        enrolled=bool(ss_data.get("enrolled", True)),
        contribution_rate=Decimal(str(ss_data.get("contribution_rate", "0.05"))),
    )

    stock_data = data.get("stock", {})
    stock = StockOption(
        has_options=bool(stock_data.get("has_options", False)),
        estimated_annual_value=Decimal(str(stock_data.get("estimated_annual_value", 0))),
        vesting_years=int(stock_data.get("vesting_years", 4)),
        cliff_years=int(stock_data.get("cliff_years", 1)),
        description=str(stock_data.get("description", "")),
    )

    leave_data = data.get("leave", {})
    leave = LeavePackage(
        annual_leave_days=int(leave_data.get("annual_leave_days", 0)),
        sick_leave_days=int(leave_data.get("sick_leave_days", 0)),
        personal_leave_days=int(leave_data.get("personal_leave_days", 0)),
    )

    benefits = [_parse_benefit(b) for b in data.get("benefits", [])]

    remote_raw = data.get("remote_policy", "on_site")
    remote_policy = RemotePolicy(remote_raw)

    return OfferInput(
        company=str(data["company"]),
        position=str(data["position"]),
        location=str(data.get("location", "")),
        monthly_salary=Decimal(str(data["monthly_salary"])),
        tax_year=int(data.get("tax_year", 2025)),
        bonus=bonus,
        ot_monthly=Decimal(str(data.get("ot_monthly", 0))),
        annual_raise_rate=Decimal(str(data.get("annual_raise_rate", 0))),
        pvd=pvd,
        social_security=ss,
        benefits=benefits,
        stock=stock,
        leave=leave,
        remote_policy=remote_policy,
        notes=str(data.get("notes", "")),
    )


def _parse_benefit(data: dict) -> Benefit:
    annual_override_raw = data.get("annual_override")
    return Benefit(
        name=str(data["name"]),
        category=BenefitCategory(data.get("category", "other")),
        monthly_value=Decimal(str(data.get("monthly_value", 0))),
        taxable=bool(data.get("taxable", False)),
        description=str(data.get("description", "")),
        annual_override=(
            Decimal(str(annual_override_raw)) if annual_override_raw is not None else None
        ),
    )
