"""
Thailand-specific financial constants.

All values defined here reference official Thai regulations.
No magic numbers should appear anywhere else in the codebase — import from here.

Sources:
    - Social Security Act (พ.ร.บ. ประกันสังคม) — SSO contribution rules
    - Revenue Code (ประมวลรัษฎากร) — PVD, SSF, RMF limits
"""

from decimal import Decimal

# ── Social Security (ประกันสังคม) ─────────────────────────────────────────────

#: Maximum monthly wage used for SS contribution base (updated to 17,500 THB).
SS_MAX_MONTHLY_WAGE: Decimal = Decimal("17500")

#: Employee contribution rate (5% of wage, capped at SS_MAX_MONTHLY_WAGE).
SS_EMPLOYEE_RATE: Decimal = Decimal("0.05")

#: Maximum monthly employee SS contribution = 17,500 × 5% = 875 THB.
SS_MAX_MONTHLY_CONTRIBUTION: Decimal = SS_MAX_MONTHLY_WAGE * SS_EMPLOYEE_RATE

#: Maximum annual employee SS contribution = 875 × 12 = 10,500 THB.
SS_MAX_ANNUAL_CONTRIBUTION: Decimal = SS_MAX_MONTHLY_CONTRIBUTION * Decimal(12)

# ── Provident Fund (กองทุนสำรองเลี้ยงชีพ) ─────────────────────────────────────

#: Maximum employee PVD contribution rate (15% of salary).
PVD_MAX_EMPLOYEE_RATE: Decimal = Decimal("0.15")

#: Maximum annual employee PVD contribution eligible for deduction.
PVD_MAX_ANNUAL_DEDUCTIBLE: Decimal = Decimal("500000")

# ── Retirement savings combined limit ─────────────────────────────────────────

#: Combined annual limit for PVD + SSF + RMF + GPF deductions.
RETIREMENT_COMBINED_MAX: Decimal = Decimal("500000")

# ── SSF (กองทุนรวมเพื่อส่งเสริมการออมระยะยาว) ────────────────────────────────

#: Maximum SSF contribution rate (30% of assessable income).
SSF_MAX_RATE: Decimal = Decimal("0.30")

#: Maximum annual SSF deduction in THB.
SSF_MAX_AMOUNT: Decimal = Decimal("200000")

# ── RMF (กองทุนรวมเพื่อการเลี้ยงชีพ) ─────────────────────────────────────────

#: Maximum RMF contribution rate (30% of assessable income).
RMF_MAX_RATE: Decimal = Decimal("0.30")

#: Maximum annual RMF deduction in THB.
RMF_MAX_AMOUNT: Decimal = Decimal("500000")

# ── Employment expense deduction ───────────────────────────────────────────────

#: Rate applied to assessable income for employment expense deduction.
EMPLOYMENT_EXPENSE_RATE: Decimal = Decimal("0.50")

#: Absolute cap on employment expense deduction.
EMPLOYMENT_EXPENSE_MAX: Decimal = Decimal("100000")

# ── Personal allowances ───────────────────────────────────────────────────────

PERSONAL_ALLOWANCE: Decimal = Decimal("60000")
SPOUSE_ALLOWANCE: Decimal = Decimal("60000")
CHILD_ALLOWANCE_PER_CHILD: Decimal = Decimal("30000")
CHILD_EDUCATION_BONUS_PER_CHILD: Decimal = Decimal("2000")
PARENT_ALLOWANCE_PER_PARENT: Decimal = Decimal("30000")
PARENT_MAX_COUNT: int = 4
DISABLED_PERSON_ALLOWANCE: Decimal = Decimal("60000")

# ── Insurance deductions ──────────────────────────────────────────────────────

LIFE_INSURANCE_MAX: Decimal = Decimal("100000")
HEALTH_INSURANCE_MAX: Decimal = Decimal("25000")
PARENT_HEALTH_INSURANCE_MAX: Decimal = Decimal("15000")

# ── Other deductions ──────────────────────────────────────────────────────────

MORTGAGE_INTEREST_MAX: Decimal = Decimal("100000")
DONATION_MULTIPLIER: Decimal = Decimal("2")
DONATION_MAX_RATE_OF_NET: Decimal = Decimal("0.10")
POLITICAL_DONATION_MAX: Decimal = Decimal("10000")
