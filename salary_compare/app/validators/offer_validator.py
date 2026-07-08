"""
Validators for OfferInput and related structures.

Raises descriptive exceptions — never returns None silently.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from app.models.deduction import DeductionInput
from app.models.offer import OfferInput


class OfferValidator:
    """Validates OfferInput before it enters the engine pipeline."""

    SUPPORTED_TAX_YEARS = (2024, 2025)

    @classmethod
    def validate(cls, offer: OfferInput) -> None:
        """Raise ValueError for any invalid field.

        Args:
            offer: The offer to validate.

        Raises:
            ValueError: With a descriptive message for every detected issue.
        """
        errors: list[str] = []

        if not offer.company.strip():
            errors.append("company name must not be empty.")
        if not offer.position.strip():
            errors.append("position must not be empty.")
        if offer.monthly_salary < Decimal(0):
            errors.append(
                f"monthly_salary must be >= 0, got {offer.monthly_salary}."
            )
        if offer.tax_year not in cls.SUPPORTED_TAX_YEARS:
            errors.append(
                f"tax_year {offer.tax_year} is not supported. "
                f"Supported years: {cls.SUPPORTED_TAX_YEARS}."
            )
        if offer.ot_monthly < Decimal(0):
            errors.append(f"ot_monthly must be >= 0, got {offer.ot_monthly}.")
        if not (Decimal(0) <= offer.annual_raise_rate <= Decimal(1)):
            errors.append(
                f"annual_raise_rate must be 0–1, got {offer.annual_raise_rate}."
            )
        if offer.pvd.enrolled and not (
            Decimal(0) <= offer.pvd.employee_rate <= Decimal("0.15")
        ):
            errors.append(
                f"pvd.employee_rate must be 0–0.15, got {offer.pvd.employee_rate}."
            )
        for benefit in offer.benefits:
            if benefit.monthly_value < Decimal(0):
                errors.append(
                    f"Benefit '{benefit.name}' monthly_value must be >= 0."
                )

        if errors:
            raise ValueError(
                f"Offer validation failed for '{offer.company}':\n"
                + "\n".join(f"  • {e}" for e in errors)
            )


class DeductionValidator:
    """Validates DeductionInput."""

    @staticmethod
    def validate(deduction: DeductionInput) -> None:
        """Raise ValueError for invalid deduction parameters.

        Args:
            deduction: The deduction input to validate.

        Raises:
            ValueError: With a descriptive message.
        """
        errors: list[str] = []

        if deduction.num_children < 0:
            errors.append("num_children must be >= 0.")
        if deduction.num_children_with_education_bonus > deduction.num_children:
            errors.append(
                "num_children_with_education_bonus cannot exceed num_children."
            )
        if deduction.num_parents < 0:
            errors.append("num_parents must be >= 0.")
        if deduction.num_parents > 4:
            errors.append("num_parents cannot exceed 4 (Thai tax law).")
        if deduction.num_disabled_persons < 0:
            errors.append("num_disabled_persons must be >= 0.")
        if not (Decimal(0) <= deduction.pvd_rate <= Decimal("0.15")):
            errors.append(f"pvd_rate must be 0–0.15, got {deduction.pvd_rate}.")

        for field_name in (
            "ssf_amount", "rmf_amount", "gpf_amount",
            "life_insurance_premium", "health_insurance_premium",
            "parent_health_insurance_premium", "mortgage_interest",
            "donation_amount", "donation_education_amount",
            "political_donation", "easy_e_receipt_amount",
        ):
            val = getattr(deduction, field_name)
            if val < Decimal(0):
                errors.append(f"{field_name} must be >= 0, got {val}.")

        if errors:
            raise ValueError(
                "Deduction validation failed:\n"
                + "\n".join(f"  • {e}" for e in errors)
            )
