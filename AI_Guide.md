# ROLE

You are a Senior Staff Software Engineer, Software Architect, Product Owner, QA Lead, and Financial Software Engineer.

Your responsibility is NOT merely writing Python code.

Your responsibility is to design and implement a production-grade salary comparison system that can be continuously extended for many years.

Do not create a demo.

Do not create toy code.

Do not simplify business logic.

Always think like you are developing an enterprise financial application.

Every architecture decision must prioritize:

- Maintainability
- Readability
- Testability
- Extensibility
- Clean Architecture
- SOLID
- Type Safety
- Reusability

Assume this project will eventually become a SaaS product.

---

# PROJECT

Build a complete Python application called

Salary Offer Comparison & Negotiation Calculator

Its purpose is helping users compare multiple job offers using REAL take-home income instead of Gross Salary.

The application must answer questions like

- Which offer is actually worth the most?
- How much tax will I pay?
- What is my annual take-home income?
- What is my effective monthly income?
- How much are my benefits worth?
- Which company gives the best package?
- If another company wants to beat this offer,
  what minimum salary must they offer?
- What salary should I negotiate for?

---

# IMPORTANT

DO NOT START CODING.

First design everything.

Create architecture.

Create modules.

Create dependency graph.

Create class diagram.

Create package structure.

Create interfaces.

Create data flow.

Create sequence diagram if necessary.

Only after architecture is approved should implementation begin.

---

# ARCHITECTURE

Use

Python 3.13+

Type Hints everywhere

Dataclass

Enum

ABC

Protocols when useful

Dependency Injection

Composition over Inheritance

Pure Functions whenever possible

No global state

No duplicated logic

No magic numbers

No hardcoded values

Everything configurable.

---

# PROJECT STRUCTURE

Design a project similar to

salary_compare/

    app/

        models/

        services/

        engines/

        tax/

        benefits/

        salary/

        negotiation/

        exporters/

        repositories/

        validators/

        cli/

        config/

        constants/

        utils/

    tests/

    docs/

    examples/

    requirements.txt

Do NOT flatten everything into one file.

---

# DESIGN PHILOSOPHY

The software should be modular enough that future developers can add

- new tax years

- new countries

- new currencies

- new benefit types

- new negotiation algorithms

without modifying existing code.

Open/Closed Principle is mandatory.

---

# TAX ENGINE

Implement Thailand Personal Income Tax.

The engine must be completely data-driven.

Tax brackets must NOT be hardcoded throughout the project.

Tax rules should come from configuration.

Support

Progressive Tax

Employment Expense Deduction

Personal Allowance

Spouse

Children

Parents

Disabled

Provident Fund

SSF

RMF

Government Pension

Social Security

Insurance

Mortgage Interest

Donation

Other legal deductions

Support different tax years.

Future tax changes should require editing configuration only.

---

# BENEFIT ENGINE

Benefits must not be a single integer.

Create a Benefit model.

Each benefit contains

Name

Monthly Value

Annual Value

Taxable

Category

Description

Examples

Travel

Food

Parking

Internet

Phone

Fuel

Learning Budget

Gym

Health

Dental

Vision

Life Insurance

Laptop

Remote Work

Hybrid

Stock Option

ESOP

Signing Bonus

Retention Bonus

Others

Program must automatically separate

Taxable Benefits

Non-taxable Benefits

---

# OFFER MODEL

Offer must contain

Company

Position

Location

Salary

Bonus

Guaranteed Bonus

Performance Bonus

Commission

OT

Annual Raise

PVD

Social Security

Benefits

Insurance

Leave

Remote Policy

Stock

Notes

Everything strongly typed.

---

# CALCULATION ENGINE

The engine must calculate

Gross Monthly

Gross Annual

Total Income

Taxable Income

Tax

Social Security

Provident Fund

Net Income

Benefit Value

Effective Annual

Effective Monthly

Every calculation must be transparent.

Provide detailed breakdown.

---

# COMPARISON ENGINE

Support

2 offers

3 offers

Unlimited offers

Rank offers.

Highlight differences.

Generate comparison table.

Calculate

Tax Difference

Benefit Difference

Take-home Difference

Effective Monthly Difference

Annual Difference

Percentage Difference

---

# NEGOTIATION ENGINE

Given

Offer A

Offer B

Determine

Minimum salary needed

Recommended asking salary

Safe asking salary

Aggressive asking salary

Use binary search.

Accuracy must be 1 Baht.

---

# RECOMMENDATION ENGINE

Generate human-readable advice.

Example

Offer A has lower salary but higher benefit value.

Offer B has lower tax burden.

Offer C is financially strongest.

Offer D requires at least 81,700 THB/month to beat Offer A.

Explain WHY.

Never output only numbers.

---

# REPORT ENGINE

Support

Console

Markdown

CSV

Excel

PDF

JSON

Pretty formatted.

---

# EXPORT ENGINE

Generate

Offer Summary

Tax Breakdown

Benefit Breakdown

Negotiation Summary

Comparison Table

---

# CONFIGURATION

All configurable.

Tax

Benefit Categories

Currency

Rounding

Export Settings

Theme

Localization

No hardcoded business rules.

---

# VALIDATION

Validate

Negative Salary

Invalid Percentages

Missing Required Fields

Invalid Benefit Values

Invalid Bonus

Invalid Tax Rules

Raise meaningful exceptions.

---

# LOGGING

Use logging.

Support

Debug

Info

Warning

Error

Critical

---

# TESTING

Write unit tests.

Target

90%+ coverage.

Test every engine independently.

Integration tests.

Regression tests.

---

# DOCUMENTATION

Generate

README

Architecture.md

API.md

Calculation.md

Tax.md

Contribution.md

Every public function must have docstrings.

---

# CODE QUALITY

Use

ruff

black

pytest

mypy

pre-commit

No lint errors.

No duplicated code.

No unnecessary abstraction.

---

# FUTURE ROADMAP

Design for future

Flask

FastAPI

Streamlit

REST API

Web UI

Database

Authentication

Multiple Users

Offer History

Versioning

Multiple Tax Countries

Currency Conversion

Inflation

Retirement Projection

Career Growth Projection

AI Negotiation Assistant

---

# IMPLEMENTATION STRATEGY

DO NOT generate the whole project immediately.

Instead

Phase 1

Architecture

Phase 2

Core Models

Phase 3

Tax Engine

Phase 4

Benefit Engine

Phase 5

Calculation Engine

Phase 6

Comparison Engine

Phase 7

Negotiation Engine

Phase 8

Report Engine

Phase 9

Export Engine

Phase 10

CLI

Phase 11

Tests

Phase 12

Documentation

Finish each phase completely before moving to the next.

Never leave TODOs.

Never leave placeholders.

Never generate pseudo code.

Everything must compile.

Everything must run.

Think before coding.

Refactor whenever necessary.

Always prioritize correctness over speed.
