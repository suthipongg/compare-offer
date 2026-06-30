"""
Flask web application for Salary Offer Comparison & Negotiation Calculator.

Run with:
    python3 -m app.web.server
or:
    python3 app/web/server.py
"""

from __future__ import annotations

import logging
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Add parent directory to sys.path so we can import app modules
_ROOT = Path(__file__).parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from flask import Flask, jsonify, render_template, request

from app.cli.prompts.offer_loader import load_offers_from_dict
from app.engines.recommendation_engine import (
    generate_comparison_advice,
    generate_negotiation_advice,
)
from app.models.deduction import DeductionInput
from app.models.negotiation import NegotiationInput
from app.services.comparison_service import ComparisonService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder="templates", static_folder="static")


@app.route("/")
def index():
    """Serve the main UI page."""
    return render_template("index.html")


@app.route("/api/compare", methods=["POST"])
def compare():
    """Compare offers endpoint.

    Expects JSON body:
    {
        "offers": [ ...offer objects... ],
        "deductions": {
            "pvd_rate": 0.05,
            "has_spouse": false,
            "num_children": 0,
            ...
        },
        "negotiation": {
            "base_idx": 0,
            "target_idx": 1
        }  // optional
    }
    """
    try:
        body = request.get_json(force=True)
        raw_offers = body.get("offers", [])
        raw_deductions = body.get("deductions", {})
        raw_negotiation = body.get("negotiation")

        offers = load_offers_from_dict(raw_offers)

        deductions = DeductionInput(
            has_spouse=bool(raw_deductions.get("has_spouse", False)),
            num_children=int(raw_deductions.get("num_children", 0)),
            num_children_with_education_bonus=int(
                raw_deductions.get("num_children_with_education_bonus", 0)
            ),
            num_parents=int(raw_deductions.get("num_parents", 0)),
            num_disabled_persons=int(raw_deductions.get("num_disabled_persons", 0)),
            pvd_rate=Decimal(str(raw_deductions.get("pvd_rate", "0"))),
            ssf_amount=Decimal(str(raw_deductions.get("ssf_amount", "0"))),
            rmf_amount=Decimal(str(raw_deductions.get("rmf_amount", "0"))),
            life_insurance_premium=Decimal(
                str(raw_deductions.get("life_insurance_premium", "0"))
            ),
            health_insurance_premium=Decimal(
                str(raw_deductions.get("health_insurance_premium", "0"))
            ),
            mortgage_interest=Decimal(str(raw_deductions.get("mortgage_interest", "0"))),
            donation_amount=Decimal(str(raw_deductions.get("donation_amount", "0"))),
        )

        service = ComparisonService()

        neg_base = None
        neg_target = None
        if raw_negotiation:
            neg_base = int(raw_negotiation.get("base_idx", 0))
            neg_target = int(raw_negotiation.get("target_idx", 1))

        comparison = service.compare_and_export(
            offers=offers,
            deduction_input=deductions,
            report_config=None,  # no file output
            negotiation_base_idx=neg_base,
            negotiation_target_idx=neg_target,
        )

        advice = generate_comparison_advice(comparison)

        # Build negotiation result if requested
        neg_result_json = None
        if neg_base is not None and neg_target is not None:
            neg_result = _run_negotiation(offers, neg_base, neg_target, deductions)
            if neg_result:
                neg_advice = generate_negotiation_advice(neg_result)
                neg_result_json = {
                    "advice": neg_advice,
                    "minimum_monthly": float(neg_result.minimum_monthly_salary),
                    "recommended_monthly": float(neg_result.recommended_monthly_salary),
                    "aggressive_monthly": float(neg_result.aggressive_monthly_salary),
                    "minimum_annual": float(neg_result.minimum_annual_salary),
                    "recommended_annual": float(neg_result.recommended_annual_salary),
                    "aggressive_annual": float(neg_result.aggressive_annual_salary),
                    "base_effective_monthly": float(neg_result.base_effective_monthly),
                    "iterations": neg_result.iterations_used,
                    "is_already_better": neg_result.is_already_better,
                }

        ranked_data = []
        for ro in comparison.ranked_offers:
            r = ro.result
            ranked_data.append({
                "rank": ro.rank,
                "company": r.offer.company,
                "position": r.offer.position,
                "location": r.offer.location,
                "gross_monthly": float(r.gross_monthly),
                "total_gross_income": float(r.total_gross_income),
                "total_tax": float(r.tax_result.total_tax),
                "effective_rate_pct": float(r.tax_result.effective_rate * 100),
                "ss_annual": float(r.social_security_annual),
                "pvd_annual": float(r.pvd_annual),
                "benefit_total_annual": float(r.benefit_summary.total_annual),
                "benefit_taxable": float(r.benefit_summary.taxable_annual),
                "benefit_non_taxable": float(r.benefit_summary.non_taxable_annual),
                "net_annual": float(r.net_annual),
                "net_monthly": float(r.net_monthly),
                "effective_annual": float(r.effective_annual),
                "effective_monthly": float(r.effective_monthly),
                "diff_vs_best": {
                    "effective_monthly": float(ro.diff_vs_best.effective_monthly_diff),
                    "effective_pct": float(ro.diff_vs_best.effective_monthly_pct),
                    "tax_diff": float(ro.diff_vs_best.tax_diff),
                    "benefit_diff": float(ro.diff_vs_best.benefit_value_diff),
                } if ro.diff_vs_best else None,
                "tax_brackets": [
                    {
                        "description": d.bracket.description,
                        "rate": float(d.bracket.rate * 100),
                        "taxable_in_bracket": float(d.taxable_in_bracket),
                        "tax_amount": float(d.tax_amount),
                    }
                    for d in r.tax_result.bracket_details
                ],
                "deductions": {
                    "employment_expense": float(r.tax_result.deduction_result.employment_expense),
                    "personal_allowance": float(r.tax_result.deduction_result.personal_allowance),
                    "spouse_allowance": float(r.tax_result.deduction_result.spouse_allowance),
                    "child_allowance": float(r.tax_result.deduction_result.child_allowance),
                    "parent_allowance": float(r.tax_result.deduction_result.parent_allowance),
                    "provident_fund": float(r.tax_result.deduction_result.provident_fund),
                    "ssf": float(r.tax_result.deduction_result.ssf),
                    "rmf": float(r.tax_result.deduction_result.rmf),
                    "life_insurance": float(r.tax_result.deduction_result.life_insurance),
                    "health_insurance": float(r.tax_result.deduction_result.health_insurance),
                    "social_security": float(r.tax_result.deduction_result.social_security),
                    "mortgage_interest": float(r.tax_result.deduction_result.mortgage_interest),
                    "donation": float(r.tax_result.deduction_result.donation),
                    "total": float(r.tax_result.deduction_result.total),
                },
                "benefits": [
                    {
                        "name": b.name,
                        "category": b.category.value,
                        "monthly": float(b.monthly_value),
                        "annual": float(b.annual_value),
                        "taxable": b.taxable,
                    }
                    for b in r.benefit_summary.benefits
                ],
            })

        return jsonify({
            "success": True,
            "ranked": ranked_data,
            "advice": advice,
            "negotiation": neg_result_json,
        })

    except ValueError as exc:
        logger.exception("Validation error in /api/compare")
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception as exc:
        logger.exception("Unexpected error in /api/compare")
        return jsonify({"success": False, "error": str(exc)}), 500


def _run_negotiation(offers, base_idx, target_idx, deductions):
    from app.benefits.valuator import BenefitEngine
    from app.engines.calculation_engine import CalculationEngine
    from app.engines.negotiation_engine import NegotiationEngine
    from app.engines.tax_engine import build_tax_engine

    try:
        base = offers[base_idx]
        target = offers[target_idx]
        tax_engine = build_tax_engine(tax_year=base.tax_year)
        calc = CalculationEngine(tax_engine=tax_engine, benefit_engine=BenefitEngine())
        neg = NegotiationEngine(calc)
        return neg.negotiate(
            NegotiationInput(
                base_offer=base,
                target_offer=target,
                deduction_input=deductions,
            )
        )
    except Exception as exc:
        logger.warning("Negotiation failed: %s", exc)
        return None


if __name__ == "__main__":
    print("🚀 Salary Compare Web UI starting at http://localhost:5055")
    app.run(host="0.0.0.0", port=5055, debug=True)
