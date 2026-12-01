# netto

[![Documentation Status](https://readthedocs.org/projects/netto/badge/?version=latest)](https://netto.readthedocs.io/en/latest/?badge=latest)
[![PyPI version](https://img.shields.io/pypi/v/netto.svg)](https://pypi.python.org/pypi/netto)
[![CI](https://github.com/0-k/netto/actions/workflows/workflow.yml/badge.svg)](https://github.com/0-k/netto/actions/workflows/workflow.yml)
[![codecov](https://codecov.io/gh/0-k/netto/branch/master/graph/badge.svg)](https://codecov.io/gh/0-k/netto)
[![License](https://img.shields.io/pypi/l/netto.svg)](LICENSE)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

**netto** is a German income tax (Einkommensteuer) and social security (Sozialabgaben) calculator written in Python. It calculates net income from gross salary considering various tax brackets, social security contributions, solidarity tax (Solidaritätszuschlag), and optional church tax.

## Features

- **Calculate net income** from gross salary with `calc_netto()`
- **Calculate required gross salary** for desired net income with `calc_inverse_netto()`
- **Support for tax years 2018-2026**, plus forecast data for 2027-2032
- **Married couples support** (Ehegattensplitting, including dual-income households)
- **Children support**: Kindergeld and Kinderfreibetrag with automatic
  Günstigerprüfung, plus the nursing care insurance effect
- **Single parents**: opt-in Entlastungsbetrag für Alleinerziehende (§ 24b EStG)
- **Optional church tax** (8-9%, configurable)
- **Public health and pension insurance** calculations
- **West-German pension deduction** (East German support planned)
- **Validated, immutable configuration** (frozen `TaxConfig` dataclass) and Pydantic-validated tax data
- **Specific exceptions**, all subclasses of `NettoError`: `InvalidSalary`, `InvalidConfiguration` and `UnsupportedTaxYear` (also `ValueError`) and `InvalidInputType` (also `TypeError`)
- **NumPy friendly**: amounts and rates may be any real number type (`int`, `float`, NumPy scalars)
- **Comprehensive documentation** on [ReadTheDocs](https://netto.readthedocs.io/)

## Installation

Install from PyPI using pip:

```bash
pip install netto
```

Requires Python 3.10 or higher.

## Quick Start

### Basic Usage

```python
from netto import calc_netto

# Calculate net income from 50,000€ gross salary (uses defaults)
net_income = calc_netto(50000)
print(f"Net income: {net_income}€")
# Output: Net income: 31667.18€
```

### Custom Configuration

```python
from netto import calc_netto, calc_inverse_netto, TaxConfig

# Configure for 2026, married couple, two children, no church tax
config = TaxConfig(
    year=2026,
    is_married=True,
    num_children=2,  # includes Kindergeld and the Günstigerprüfung
    church_tax=0.0,  # Set to 0.09 for 9% church tax
    extra_health_insurance=0.017,  # Your Krankenkasse's Zusatzbeitrag
    # (omit to use the year's average)
)

# Calculate net income
net = calc_netto(50000, config=config)
print(f"Net income: {net}€")

# Calculate required gross salary for desired net income
gross = calc_inverse_netto(35000, config=config)
print(f"Required gross: {gross}€")
```

### Dual-Income Married Couples

For jointly assessed couples where both partners work, pass the spouse's
salary as `partner_salary`. Income tax is assessed jointly (Ehegattensplitting)
while social security contributions are calculated per person:

```python
from netto import calc_netto, calc_inverse_netto, TaxConfig

config = TaxConfig(year=2025, is_married=True, church_tax=0.0)

# Combined household net income for 80,000€ + 50,000€ gross salaries
household_net = calc_netto(80000, config=config, partner_salary=50000)
print(f"Household net income: {household_net}€")

# Required primary salary for a desired household net income,
# with the partner salary fixed
gross = calc_inverse_netto(90000, config=config, partner_salary=50000)
print(f"Required gross: {gross}€")
```

### With Deductibles and Verbose Output

```python
from netto import calc_netto, TaxConfig

config = TaxConfig(year=2024)

# Calculate with 2000€ deductibles and verbose output
net = calc_netto(
    salary=60000,
    deductibles=2000,  # e.g., professional expenses
    verbose=True,  # Print detailed breakdown
    config=config,
)
```

### Advanced: Using Helper Functions

For more granular control, you can use the intermediate calculation functions:

```python
from netto import (
    calc_taxable_income,
    calc_deductible_social_security,
    get_marginal_tax_rate,
)

salary = 50000

# Calculate deductible social security contributions
deductible_social_security = calc_deductible_social_security(salary)

# Calculate taxable income
taxable_income = calc_taxable_income(
    salary=salary, deductible_social_security=deductible_social_security
)

# Get marginal tax rate for this income level
marginal_rate = get_marginal_tax_rate(taxable_income)
print(f"Marginal tax rate: {marginal_rate:.1%}")
```

## Configuration

The `TaxConfig` dataclass provides type-safe configuration. It is immutable
(frozen): derive a variant with `dataclasses.replace(config, year=2026)`,
which validates the new values.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `year` | int | 2025 | Tax year (2018-2026 enacted law, 2027-2032 forecast) |
| `is_married` | bool | False | Married status (Ehegattensplitting) |
| `has_children` | bool | False | Has (or ever had) children — removes the nursing insurance childless surcharge. Implied by `num_children > 0` |
| `num_children` | int | 0 | Children entitled to Kindergeld. When set, `calc_netto` includes Kindergeld and applies the Günstigerprüfung (Kindergeld vs. Kinderfreibetrag) |
| `church_tax` | float | 0.09 | Church tax rate as a fraction (0.09 or 0.08 depending on the state; 0.0 for none) |
| `extra_health_insurance` | float \| None | None | Total health insurance Zusatzbeitrag. `None` uses the official year-specific average (e.g. 2.9% in 2026); set explicitly to match your Krankenkasse |
| `single_parent` | bool | False | Claim the Entlastungsbetrag für Alleinerziehende (§ 24b EStG: 4,260 € plus 240 € per further child since 2023). Opt-in; requires `is_married=False` and `num_children > 0` |

## Supported Tax Years

| Year      | Status | Notes |
|-----------|--------|-------|
| 2018-2026 | Fully supported | Enacted tax law |
| 2027      | Draft / forecast | Social security ceilings and average Zusatzbeitrag per the cabinet draft of 2026-10-07 (Bundesrat consent pending) — verify against the final Sozialversicherungsrechengrößen-Verordnung 2027 and the law enacting the extraordinary health-ceiling step; tax side is a forecast |
| 2028-2032 | Forecast | Estimates for planning; see `netto/data/README.md` for assumptions |

## Scope and Limitations

netto computes the **yearly income tax assessment** (Einkommensteuer-Veranlagung)
of an employee, not the monthly wage tax withholding (Lohnsteuer). Consequently:

- **Tax classes (Steuerklassen)** are not an input: they only change how much is
  withheld during the year, not the tax finally owed. Use `is_married` (and
  `partner_salary`) for joint assessment.
- **Non-cash benefits** (geldwerter Vorteil, e.g. a company car) are taxable
  wages subject to social security: add them to `salary` and subtract them
  from the result again, as they are not paid out.
- **Single parents**: the Entlastungsbetrag für Alleinerziehende (§ 24b EStG)
  is only deducted with `TaxConfig(single_parent=True)`. It is opt-in because
  not every unmarried parent qualifies (the child must live in the household
  and no other adult may share it). The transfer of the other parent's half
  of the Kinderfreibetrag is not modeled.
- **Accuracy**: `calc_income_tax` implements the tariff of § 32a EStG to the
  letter (taxable income and tax rounded down to full euros). `calc_netto`
  integrates the marginal tax rate without that rounding, so for a given
  taxable income its tax matches the official calculator to about 1 EUR
  (about 2 EUR under splitting).
- **Health insurance deduction**: the deductible health contribution is the
  contribution less 4 % for the Krankengeld entitlement, as in the assessment
  (§ 10 Abs. 1 Nr. 3 S. 4 EStG). The wage tax withholding (Vorsorgepauschale,
  § 39b EStG) uses the reduced contribution rate instead, so wage tax
  calculators can differ by a few euros of tax per year.
- **Saxony**: the different employer/employee split of the nursing care
  contribution in Saxony (the employee pays 0.5 percentage points more) is
  not modeled; the nationwide equal split is used.
- Not modeled: private health insurance, the East German pension contribution
  ceiling (pre-2025), Midijob/Minijob rules, self-employment, capital gains,
  and the deduction of church tax as a special expense.

## Documentation

Full documentation is available at [netto.readthedocs.io](https://netto.readthedocs.io/).

## Data Sources

All tax calculations are based on official German government sources:

- **Tax Calculation Formulas**: [BMF Tarifhistorie](https://www.bmf-steuerrechner.de/javax.faces.resource/2025_1_14_Tarifhistorie_Steuerrechner.pdf.xhtml)
- **Wage Tax Calculator**: [BMF Lohnsteuerrechner](https://www.bmf-steuerrechner.de/)
- **Social Security Deductible**: [Vorsorgepauschale](https://www.lohn-info.de/vorsorgepauschale.html)
- **Social Security Rates**: [Sozialversicherungsbeiträge](https://www.lohn-info.de/sozialversicherungsbeitraege2024.html)
- **Solidarity Tax**: [Solidaritätszuschlag](https://www.lohn-info.de/solizuschlag.html)
- **Taxable Income Calculator**: [Reverse Calculator](https://udo-brechtel.de/mathe/est_gsv/reverse_zve_brutto.htm)

## Development

### Setup

```bash
# Clone the repository
git clone https://github.com/0-k/netto.git
cd netto

# Install in development mode with dev dependencies
pip install -e .
pip install -r requirements-dev.txt

# Set up pre-commit hooks (recommended)
pre-commit install
```

Pre-commit hooks automatically run ruff linting and formatting before each commit, preventing CI failures.

### Running Tests

```bash
# First-time setup: install package in editable mode
pip install -e .

# Run all tests with coverage
python -m pytest --cov=netto test/

# Run specific test file
python -m pytest test/test_main.py -v
```

**Note**: Use `python -m pytest` (not just `pytest`) to ensure tests run in the correct Python environment where netto is installed.

### Code Quality

```bash
# Format code
ruff format .

# Lint code
ruff check .

# Fix linting issues automatically
ruff check --fix .
```

### Building Documentation

```bash
cd docs/
make html
# Open docs/_build/html/index.html in your browser
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Credits

Created and maintained by Martin Klein (hi@martinklein.co).

**Repository**: https://github.com/0-k/netto
**Documentation**: https://netto.readthedocs.io/
**PyPI**: https://pypi.org/project/netto/

---

© 2023-2026 Martin Klein
