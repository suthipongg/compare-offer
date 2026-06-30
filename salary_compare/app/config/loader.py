"""
Configuration loader.

Reads YAML config files and deserialises them into typed dataclasses.
All file I/O is isolated here — engines receive typed objects, not raw dicts.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from pathlib import Path

import yaml

from app.models.tax import DeductionLimits, TaxBracket, TaxYearConfig

logger = logging.getLogger(__name__)

# Default location of config directory (relative to package root).
_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"


def _to_decimal(value: object) -> Decimal:
    """Convert YAML numeric value to Decimal safely."""
    if value is None:
        return Decimal(0)
    return Decimal(str(value))


def load_tax_config(tax_year: int, config_dir: Path | None = None) -> TaxYearConfig:
    """Load and parse the tax configuration for a given year.

    Args:
        tax_year: Calendar year (e.g. 2024 or 2025).
        config_dir: Override the default config directory path.
            Useful in tests to point at fixture configs.

    Returns:
        Fully-typed :class:`~app.models.tax.TaxYearConfig`.

    Raises:
        FileNotFoundError: When the config file does not exist.
        KeyError: When required keys are missing from the YAML.
        ValueError: When parsed values are out of acceptable range.
    """
    base = config_dir if config_dir is not None else _CONFIG_DIR
    config_path = base / "tax" / f"thailand_{tax_year}.yaml"

    if not config_path.exists():
        raise FileNotFoundError(
            f"Tax config for year {tax_year} not found at: {config_path}"
        )

    logger.debug("Loading tax config from %s", config_path)

    with config_path.open(encoding="utf-8") as fh:
        raw: dict = yaml.safe_load(fh)

    brackets = _parse_brackets(raw["brackets"])
    deduction_limits = _parse_deduction_limits(raw["deductions"])

    config = TaxYearConfig(
        tax_year=int(raw["tax_year"]),
        country=str(raw["country"]),
        currency=str(raw["currency"]),
        brackets=tuple(brackets),
        deduction_limits=deduction_limits,
    )
    logger.info("Tax config loaded: country=%s year=%d", config.country, config.tax_year)
    return config


def _parse_brackets(raw_brackets: list[dict]) -> list[TaxBracket]:
    """Parse raw YAML bracket list into :class:`~app.models.tax.TaxBracket` objects."""
    brackets: list[TaxBracket] = []
    for item in raw_brackets:
        max_val = item.get("max")
        brackets.append(
            TaxBracket(
                min_income=_to_decimal(item["min"]),
                max_income=_to_decimal(max_val) if max_val is not None else None,
                rate=_to_decimal(item["rate"]),
                description=str(item.get("description", "")),
            )
        )
    return brackets


def _parse_deduction_limits(raw: dict) -> DeductionLimits:  # noqa: PLR0914
    """Parse the ``deductions`` section of a tax YAML into :class:`~app.models.tax.DeductionLimits`."""

    def _get(key: str, sub_key: str, default: str = "0") -> Decimal:
        section = raw.get(key, {})
        val = section.get(sub_key, default)
        return _to_decimal(val)

    easy_e = _get("easy_e_receipt", "max_amount", "0")

    return DeductionLimits(
        employment_expense_rate=_get("employment_expense", "rate", "0.50"),
        employment_expense_max=_get("employment_expense", "max_amount", "100000"),
        personal_allowance=_get("personal_allowance", "amount", "60000"),
        spouse_allowance=_get("spouse_allowance", "amount", "60000"),
        child_amount_per_child=_get("child_allowance", "amount_per_child", "30000"),
        child_education_bonus_per_child=_get(
            "child_education_bonus", "amount_per_child", "2000"
        ),
        parent_amount_per_parent=_get("parent_allowance", "amount_per_parent", "30000"),
        max_parents=int(raw.get("parent_allowance", {}).get("max_parents", 4)),
        disabled_person_amount=_get(
            "disabled_person_allowance", "amount_per_person", "60000"
        ),
        pvd_max_rate=_get("provident_fund", "max_rate", "0.15"),
        pvd_max_amount=_get("provident_fund", "max_amount", "500000"),
        ssf_max_rate=_get("ssf", "max_rate", "0.30"),
        ssf_max_amount=_get("ssf", "max_amount", "200000"),
        rmf_max_rate=_get("rmf", "max_rate", "0.30"),
        rmf_max_amount=_get("rmf", "max_amount", "500000"),
        retirement_combined_max=_get("rmf", "combined_limit_with_pvd_ssf_gpf", "500000"),
        life_insurance_max=_get("life_insurance", "max_amount", "100000"),
        health_insurance_max=_get("health_insurance", "max_amount", "25000"),
        parent_health_insurance_max=_get(
            "parent_health_insurance", "max_amount", "15000"
        ),
        mortgage_interest_max=_get("mortgage_interest", "max_amount", "100000"),
        donation_rate=_get("donation_general", "rate", "2.0"),
        donation_max_rate_of_net=_get(
            "donation_general", "max_rate_of_net_income", "0.10"
        ),
        political_donation_max=_get("donation_political", "max_amount", "10000"),
        easy_e_receipt_max=easy_e,
    )
