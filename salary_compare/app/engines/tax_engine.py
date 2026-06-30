"""
Tax engine — public façade.

Provides :class:`TaxEngine`, which wraps the country-specific calculator and
exposes a unified interface that satisfies :class:`~app.tax.protocols.ITaxEngine`.
The engine is constructed via the :func:`build_tax_engine` factory which
handles config loading and calculator selection based on country/year.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from pathlib import Path

from app.config.loader import load_tax_config
from app.models.deduction import DeductionInput
from app.models.offer import SocialSecurityInput
from app.models.tax import TaxResult, TaxYearConfig
from app.tax.thailand.calculator import ThailandTaxCalculator

logger = logging.getLogger(__name__)

# Registry of supported country codes → calculator classes.
# To add a new country: create a calculator and register it here.
_CALCULATOR_REGISTRY: dict[str, type] = {
    "TH": ThailandTaxCalculator,
}


class TaxEngine:
    """Unified tax engine that delegates to a country-specific calculator.

    This class is the primary object the rest of the application interacts
    with. It implements the :class:`~app.tax.protocols.ITaxEngine` Protocol.

    Args:
        config: Parsed :class:`~app.models.tax.TaxYearConfig`.
        social_security_input: Default SS enrolment for calculations.
            Can be overridden per call.
    """

    def __init__(
        self,
        config: TaxYearConfig,
        social_security_input: SocialSecurityInput | None = None,
    ) -> None:
        self._config = config
        self._ss_input = social_security_input or SocialSecurityInput()

        calculator_cls = _CALCULATOR_REGISTRY.get(config.country)
        if calculator_cls is None:
            raise ValueError(
                f"No tax calculator registered for country '{config.country}'. "
                f"Supported: {list(_CALCULATOR_REGISTRY.keys())}"
            )
        self._calculator: ThailandTaxCalculator = calculator_cls(config)
        logger.info(
            "TaxEngine initialised: country=%s year=%d",
            config.country,
            config.tax_year,
        )

    @property
    def tax_year(self) -> int:
        """The tax year this engine is configured for."""
        return self._config.tax_year

    @property
    def country(self) -> str:
        """ISO 3166-1 alpha-2 country code."""
        return self._config.country

    def calculate(
        self,
        gross_annual_income: Decimal,
        deduction_input: DeductionInput,
        social_security_input: SocialSecurityInput | None = None,
    ) -> TaxResult:
        """Compute tax for the given income and deductions.

        Args:
            gross_annual_income: Total assessable annual income in THB.
            deduction_input: Deduction claim parameters.
            social_security_input: Override SS enrolment for this call.
                Falls back to the engine-level default.

        Returns:
            :class:`~app.models.tax.TaxResult` with complete breakdown.
        """
        ss = social_security_input if social_security_input is not None else self._ss_input
        return self._calculator.calculate(
            gross_annual_income=gross_annual_income,
            deduction_input=deduction_input,
            social_security_input=ss,
        )


def build_tax_engine(
    tax_year: int,
    country: str = "TH",
    social_security_input: SocialSecurityInput | None = None,
    config_dir: Path | None = None,
) -> TaxEngine:
    """Factory function: load config and construct a :class:`TaxEngine`.

    Args:
        tax_year: Tax year to load (e.g. 2025).
        country: ISO country code (currently only "TH" supported).
        social_security_input: SS enrolment defaults for the engine.
        config_dir: Optional override for the config directory (useful in tests).

    Returns:
        Ready-to-use :class:`TaxEngine`.
    """
    config = load_tax_config(tax_year=tax_year, config_dir=config_dir)
    return TaxEngine(config=config, social_security_input=social_security_input)
