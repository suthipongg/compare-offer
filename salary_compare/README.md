# Salary Offer Comparison & Negotiation Calculator

A **production-grade** Python CLI application that helps you compare multiple job offers using **real take-home income** — after Thai Personal Income Tax, Social Security, and Provident Fund deductions.

## Features

- 🧾 **Real Take-Home Income**: Compares offers by effective monthly income, not gross salary
- 🇹🇭 **Thai PIT Engine**: Full progressive tax calculation with all legal deductions (2024/2025)
- 🎁 **Benefit Valuation**: Separates taxable vs non-taxable benefits automatically
- 📊 **Unlimited Offers**: Compare 2 or more offers simultaneously
- 🤝 **Negotiation Engine**: Binary search with 1-THB precision to find your minimum asking salary
- 💬 **Plain-English Advice**: Always explains the *why*, never just numbers
- 📄 **Multiple Export Formats**: Console, Markdown, JSON, CSV

## Quick Start

```bash
cd salary_compare
pip install -r requirements.txt
python3 -m app.cli.main compare examples/sample_offers.json --negotiate-base 0 --negotiate-target 1
```

## Usage

### Compare Offers

```bash
# Compare from JSON file (console output)
python3 -m app.cli.main compare your_offers.json

# With negotiation: find minimum salary for offer #1 to beat offer #0
python3 -m app.cli.main compare your_offers.json --negotiate-base 0 --negotiate-target 1

# Export to Markdown
python3 -m app.cli.main compare your_offers.json --format markdown --output report.md

# Export to JSON
python3 -m app.cli.main compare your_offers.json --format json --output report.json

# Export to CSV
python3 -m app.cli.main compare your_offers.json --format csv --output report.csv

# With PVD deduction (5% rate)
python3 -m app.cli.main compare your_offers.json --pvd-rate 0.05
```

### Negotiate Only

```bash
# Find minimum salary for offer #1 to beat offer #0
python3 -m app.cli.main negotiate your_offers.json --base 0 --target 1

# With custom margins
python3 -m app.cli.main negotiate your_offers.json --margin 0.08 --aggressive-margin 0.15
```

## Offer JSON Format

```json
[
  {
    "company": "Acme Corp",
    "position": "Senior Engineer",
    "location": "Bangkok",
    "monthly_salary": 120000,
    "tax_year": 2025,
    "remote_policy": "hybrid",
    "bonus": {
      "guaranteed_months": 1,
      "performance_min_months": 0,
      "performance_max_months": 3
    },
    "pvd": {
      "enrolled": true,
      "employee_rate": 0.05,
      "employer_rate": 0.05
    },
    "social_security": { "enrolled": true },
    "benefits": [
      {
        "name": "Meal Allowance",
        "category": "food",
        "monthly_value": 2000,
        "taxable": false
      }
    ],
    "leave": {
      "annual_leave_days": 15,
      "sick_leave_days": 30,
      "personal_leave_days": 3
    }
  }
]
```

See `examples/sample_offers.json` for a full 3-offer example.

## Tax Deductions Supported

| Deduction | Rule |
|---|---|
| Employment Expense | 50% of income, max ฿100,000 |
| Personal Allowance | ฿60,000 |
| Spouse Allowance | ฿60,000 |
| Children | ฿30,000/child |
| Parents | ฿30,000/parent (max 4) |
| PVD | Up to 15% of salary, max ฿500,000 |
| SSF | Up to 30% of income, max ฿200,000 |
| RMF | Up to 30% of income, max ฿500,000 |
| Social Security | Capped at ฿9,000/year |
| Life Insurance | Max ฿100,000 |
| Health Insurance | Max ฿25,000 |
| Mortgage Interest | Max ฿100,000 |
| Donations | 2× actual, max 10% of net income |

## Architecture

```
salary_compare/
├── app/
│   ├── models/          # Pure data models (Dataclass, Enum)
│   ├── engines/         # Tax, Benefit, Calculation, Comparison, Negotiation
│   ├── tax/thailand/    # Thai PIT: brackets + deductions + calculator
│   ├── benefits/        # Benefit valuation engine
│   ├── negotiation/     # Binary search negotiation strategy
│   ├── exporters/       # Console, Markdown, JSON, CSV
│   ├── services/        # Orchestration layer
│   ├── validators/      # Input validation
│   ├── config/          # YAML config loader
│   ├── constants/       # Thailand financial constants
│   └── cli/             # Click commands
├── config/
│   ├── tax/             # thailand_2024.yaml, thailand_2025.yaml
│   ├── benefits.yaml
│   └── app.yaml
├── tests/               # 54 tests, all passing
└── examples/            # sample_offers.json
```

## Running Tests

```bash
python3 -m pytest tests/ -v --no-cov
```

## Design Principles

- **Open/Closed**: Add new tax year → edit only YAML config, no code changes
- **Clean Architecture**: CLI → Services → Engines → Models (unidirectional dependencies)
- **Protocol-based abstraction**: All engines implement structural protocols, no inheritance required
- **`Decimal` everywhere**: Financial precision, no float rounding errors
- **Pure functions**: Tax and deduction calculations are stateless pure functions
- **No magic numbers**: All constants in `app/constants/thailand.py`
