"""
Exporter protocols.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.models.comparison import ComparisonResult
from app.models.negotiation import NegotiationResult
from app.models.report import ReportConfig


@runtime_checkable
class IExporter(Protocol):
    """Structural protocol for all output exporters."""

    def export(
        self,
        comparison: ComparisonResult,
        config: ReportConfig,
        negotiation: NegotiationResult | None = None,
        advice: list[str] | None = None,
    ) -> None:
        """Write the report to the configured destination.

        Args:
            comparison: Ranked comparison result.
            config: Report configuration (format, path, flags).
            negotiation: Optional negotiation result to include.
            advice: Pre-generated recommendation text lines.
        """
        ...
