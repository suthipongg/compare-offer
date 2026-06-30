"""
Report domain models.

Configuration and output structures for the report and export engines.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ReportFormat(str, Enum):
    """Supported output formats."""

    CONSOLE = "console"
    MARKDOWN = "markdown"
    JSON = "json"
    CSV = "csv"


@dataclass
class ReportConfig:
    """Configuration controlling how reports are generated.

    Attributes:
        format: Output format to use.
        output_path: File path for file-based formats.
            ``None`` means write to stdout (console).
        show_tax_breakdown: Include per-bracket tax details in report.
        show_deduction_breakdown: Include itemised deduction table.
        show_benefit_breakdown: Include per-benefit value table.
        show_negotiation_summary: Include negotiation advice section.
        currency_symbol: Symbol prepended to monetary values.
        decimal_places: Number of decimal places for monetary display.
    """

    format: ReportFormat = ReportFormat.CONSOLE
    output_path: Path | None = None
    show_tax_breakdown: bool = True
    show_deduction_breakdown: bool = True
    show_benefit_breakdown: bool = True
    show_negotiation_summary: bool = True
    currency_symbol: str = "฿"
    decimal_places: int = 2
