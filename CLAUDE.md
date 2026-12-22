# Claude.md - Netto Project Guide

## Project Overview

**Netto** is a German income tax (Einkommensteuer) and social security (Sozialabgaben) calculator written in Python. It calculates net income from gross salary considering various tax brackets, social security contributions, solidarity tax (Solidaritätszuschlag), and optional church tax.

**Current Version**: 0.3.0

**Supported Tax Years**: 2018-2026 (enacted law), 2027-2032 (forecast data, regenerable via `scripts/generate_forecast.py`)

**Key Features**:
- Calculate net income from gross salary (`calc_netto`)
- Calculate required gross salary for desired net income (`calc_inverse_netto`)
- Support for married couples (Ehegattensplitting), including dual-income households via `partner_salary`
- Support for children (affects nursing insurance)
- Optional church tax
- Public health and pension insurance
- West-German pension deduction

## Architecture

### Project Structure

```
netto/
├── netto/               # Main library code
│   ├── __init__.py     # Package initialization
│   ├── main.py         # Main API (calc_netto, calc_inverse_netto)
│   ├── config.py       # TaxConfig dataclass
│   ├── data_loader.py  # Data loader with Pydantic validation
│   ├── exceptions.py   # NettoError hierarchy (subclasses of ValueError)
│   ├── taxes_income.py # Income tax calculations
│   ├── taxes_other.py  # Solidarity and church tax
│   ├── taxes_children.py # Kindergeld and Günstigerprüfung
│   ├── social_security.py  # Social security calculations
│   └── data/           # Tax data (JSON files with validation, shipped in the wheel)
│       ├── tax_curves/     # Income tax brackets by year
│       ├── social_security/ # Social security rates by year
│       ├── soli/           # Solidarity tax parameters
│       ├── pension_factors/ # Pension correction factors
│       ├── deductions/     # Lump-sum deductions (Pauschbeträge) by year
│       ├── children/       # Kindergeld and Kinderfreibetrag by year
│       └── README.md       # Data structure documentation
├── scripts/            # Maintenance scripts (forecast data generator)
├── test/               # Test suite (pytest)
├── docs/               # Sphinx documentation
├── examples/           # Usage examples
└── .github/workflows/  # CI/CD pipelines
```

### Core Components

#### 1. Configuration (`config.py`)
- **TaxConfig dataclass**: Central configuration for all calculations
  - `year`: Tax year (2018-2032; 2027+ are forecasts)
  - `has_children`: Affects nursing insurance extra rate
  - `is_married`: Joint assessment (Ehegattensplitting): splitting tariff and doubled soli exemption threshold
  - `extra_health_insurance`: Total health Zusatzbeitrag; `None` (default) uses the year's official average from `netto/data/social_security/`
  - `church_tax`: Church tax rate (default: 0.09, set to 0.0 for none)
  - `single_parent`: Opt-in Entlastungsbetrag für Alleinerziehende (§ 24b EStG); requires unmarried with `num_children > 0`
- Frozen (immutable) dataclass: derive variants with `dataclasses.replace`, never assign to fields
- Includes validation in `__post_init__` (raises `UnsupportedTaxYear` / `InvalidConfiguration` / `InvalidInputType`, the latter a `TypeError`)

#### 2. Tax Data (`data_loader.py`)
**✅ REFACTORED TO STRUCTURED DATA**

Contains data loader with Pydantic validation for:
- `tax_curve`: Progressive income tax brackets by year
- `social_security_curve`: Social security limits and rates
- `soli_curve`: Solidarity tax parameters
- `pension_factors`: Pension deduction factors
- `deductions`: Lump-sum deductions (Werbungskosten- and Sonderausgaben-Pauschbetrag) by year
- `child_benefits`: Kindergeld and Kinderfreibetrag by year

**Benefits of Current Structure**:
- JSON files in `netto/data/` directory for easy editing
- Pydantic schema validation ensures data integrity
- Easy to audit changes via git diffs
- Simple to extend to new years (just add new JSON files)
- Clear separation between code and data

#### 3. Main API (`main.py`)

**calc_netto(salary, deductibles=0, verbose=False, config=None, partner_salary=0, progression_income=0)**
- `progression_income`: tax-free benefits under the Progressionsvorbehalt
  (§ 32b EStG, e.g. Elterngeld) — raise the rate on the taxable income, not
  added to the result
- Calculates net income from gross salary
- `partner_salary`: spouse's gross salary for dual-income couples (requires `is_married=True`);
  social security is calculated per person, income tax jointly; returns household net income
- Returns rounded float (2 decimal places)
- Workflow:
  1. Calculate deductible social security (`calc_deductible_social_security`, per earner)
  2. Calculate taxable income (`calc_taxable_income`)
  3. Calculate income tax via integration (`calc_income_tax_by_integration`)
  4. Calculate soli, church tax, social security (per earner)
  5. Return: salary (+ partner_salary) - all taxes and contributions

**calc_inverse_netto(desired_netto, deductibles=0, config=None, partner_salary=0, progression_income=0)**
- Calculates required gross salary for desired net income
- With `partner_salary`, solves for the primary salary while keeping the partner salary fixed
- Uses a bracketing root finder (scipy.optimize.brentq); net income is a step
  function of gross, so the roundtrip is exact to within 1 EUR
- Returns rounded integer

#### 4. Tax Calculations

**Income Tax** (`taxes_income.py`):
- Progressive tax curve with 4 brackets (0-3)
- German tax formula implementation
- Integration-based calculation for accuracy
- Married couples: splitting tariff (2 × tax(income/2)), implemented by stretching
  the marginal rate curve in the integration method and by halving/doubling in the exact formula
- Year-aware lump-sum deductions (Werbungskosten- and Sonderausgaben-Pauschbetrag)
  from `netto/data/deductions/`, applied per earner / doubled for joint assessment

**Other Taxes** (`taxes_other.py`):
- **Solidarity Tax (Soli)**: Reduced significantly in 2021
  - Pre-2021: 5.5% on income tax above threshold
  - 2021+: Phased reduction, only affects high earners
  - Exemption threshold (Freigrenze) doubles for jointly assessed couples
- **Church Tax**: Optional, typically 8-9% of income tax

**Social Security** (`social_security.py`):
- Pension insurance (Rentenversicherung)
- Unemployment insurance (Arbeitslosenversicherung)
- Health insurance (Krankenversicherung)
- Nursing care insurance (Pflegeversicherung)
  - Extra rate for childless individuals (Kinderlosenzuschlag)
  - Child discount 0.25 pp per child from the 2nd to the 5th (from 2023-07,
    `num_children`)

## Development Guidelines

### Code Style
- **Formatter & Linter**: Ruff (line length: 88)
  - Replaces Black, isort, and Flake8 with a single fast tool
  - Uses Black-compatible 88 character line length (industry standard)
  - Configuration in `pyproject.toml`
- **Type Hints**: Use type hints for all public functions
- **Docstrings**: NumPy-style docstrings with Parameters, Returns, Examples

### Testing
**Framework**: pytest (migrated from unittest)

**Test Coverage**:
- Target: >80% code coverage
- CI runs pytest with coverage reporting to Codecov
- Tests should cover:
  - Various salary ranges
  - Different configurations (married, children, church tax)
  - Edge cases (zero income, very high income)
  - Inverse calculations

### Python Version Support
- **Minimum**: Python 3.10
- **Tested**: 3.10, 3.11, 3.12, 3.13, 3.14
- Uses modern Python features (frozen dataclasses with slots, union types with `|`)

## Release 0.2.0 - Preparation Tasks

### Remaining Tasks

#### 1. Replace Forecast Data with Enacted Law (Ongoing)
**Status**: 🔮 2027-2032 use forecast data

**Current State**:
- ✅ 2018-2026: Complete with all constants
- 🔶 2027: social security as fixed for 2027 (checked 2026-12-22, sources in `netto/data/README.md`): ceilings 106,200 / 76,500 (Sozialversicherungsrechengrößen-Verordnung 2027, Bundesrat 2026-11-20), average Zusatzbeitrag 2.9%, rates unchanged, Kinderlosenzuschlag 0.9% (Pflegeneuordnungsgesetz, Bundesrat 2026-12-18, promulgation pending); tax side still forecast (Einkommensteuerreformgesetz 2027 was still in parliament on 2026-12-22; its draft has a 47% step that needs a fifth bracket in the schema)
- 🔮 2027-2032: Forecast data from `scripts/generate_forecast.py` (social security extrapolated from its own `SOCIAL_SECURITY_BASE_YEAR`)

**Required Data Sources**:
- [BMF Tarifhistorie](https://www.bmf-steuerrechner.de/Tarifhistorie_Steuerrechner.pdf)
- [BMF Lohnsteuerrechner](https://www.bmf-steuerrechner.de/)
- [Social Security Rates](https://www.lohn-info.de/sozialversicherungsbeitraege2024.html)

**Tasks**:
1. Monitor official sources for newly enacted tax data (yearly)
2. Overwrite the forecast JSON files in `netto/data/` with official values as they are enacted
3. Verify calculations against official BMF calculators
4. Re-run `scripts/generate_forecast.py` if forecast assumptions change; it only
   writes years after its `BASE_YEAR`, so raise `BASE_YEAR` once a forecast year
   has been replaced with enacted law

**Tax Curve Constants Explanation**:
The `const` values are polynomial coefficients used in German tax calculation:
- Bracket 0: No constants (below basic allowance, 0% tax)
- Bracket 1: [a, b] for linear progression zone
- Bracket 2: [a, b, c] for first progression zone
- Bracket 3: [a, b] for top tax rate

### Completed Tasks

The following tasks have been completed in v0.2.0:

- ✅ **ReadTheDocs Configuration**: Added `.readthedocs.yml` for proper documentation building
- ✅ **Refactor const.py to Structured Data**: Migrated from hardcoded Python dictionaries to validated JSON files
- ✅ **Migrate to Pytest**: Converted test suite from unittest to pytest
- ✅ **Error handling**: `netto/exceptions.py` (`NettoError`; `UnsupportedTaxYear`, `InvalidSalary`, `InvalidConfiguration` are also `ValueError`, `InvalidInputType` is also `TypeError`); amounts must be finite and non-negative real numbers (NumPy scalars included), rates fractions in 0..1
- ✅ **Switch to Ruff**: Replaced Black, isort, and Flake8 with Ruff for faster linting and formatting

### Future Enhancements (Post 0.2.0)

**v0.3.0 - API Improvements:**
- [ ] **Overloaded parameters for helper functions** - Allow functions to accept either `salary` OR calculated values (e.g., `taxable_income`)
  - Eliminates redundant parameter passing (currently need to pass `salary` multiple times)
  - Example: `get_marginal_tax_rate()` could accept either `salary` or `taxable_income`
  - Implementation approach:
    ```python
    def get_marginal_tax_rate(
        salary: float | None = None,
        taxable_income: float | None = None,
        config: TaxConfig | None = None,
    ) -> float:
        if salary is not None:
            # Auto-calculate taxable_income from salary
            deductible_ss = calc_deductible_social_security(salary, config)
            taxable_income = calc_taxable_income(salary, deductible_ss)
        return _calculate_rate(taxable_income, config)
    ```
  - Benefits: Cleaner API, less verbose for common use cases, still allows granular control
  - Apply to: `get_marginal_tax_rate()`, `calc_taxable_income()`, and similar functions

**Other enhancements:**
- [x] Calculate support for children (Kindergeld/Kinderfreibetrag with Günstigerprüfung) — done in 0.2.0
- [ ] Kinderfreibetrag-Übertragung for single parents; higher pre-2023 Kindergeld for 3rd+ children
- [ ] Implement correct pension deductible for East Germany
- [ ] Add support for self-employed individuals
- [ ] Add support for capital gains tax (Kapitalertragsteuer)
- [ ] Multi-year tax planning calculations

## Common Tasks

### Running Tests

```bash
# First, install package in editable mode (required for imports to work)
pip install -e .

# Run with pytest (use python -m to ensure correct environment)
python -m pytest test/ -v

# Run with coverage
python -m pytest --cov=netto test/

# Run specific test file
python -m pytest test/test_main.py -v

# Alternative: Use pytest's import mode (like CI does)
python -m pytest --import-mode=append test/
```

**Important**: Always use `python -m pytest` (not just `pytest`) to ensure tests run in the same Python environment where you installed the package. This avoids `ModuleNotFoundError` when using UV or other tool managers.

### Building Documentation

```bash
cd docs/
make html
# Open docs/_build/html/index.html in browser
```

### Linting and Formatting

```bash
# Format with ruff
ruff format .

# Lint with ruff
ruff check .

# Fix linting issues automatically
ruff check --fix .
```

### Local Development

```bash
# Install in development mode
pip install -e .

# Install with dev dependencies
pip install -r requirements-dev.txt

# Set up pre-commit hooks (recommended)
pre-commit install

# Run pre-commit on all files (optional, to test)
pre-commit run --all-files

# Run examples
python examples/examples.py
```

**Pre-commit hooks** automatically run ruff linting and formatting before each commit, preventing CI failures. This is highly recommended for all contributors.

### Updating Tax Data

**Current Process**:
1. Create new JSON file in `netto/data/tax_curves/YEAR.json` (copy and modify from previous year)
2. Create new JSON file in `netto/data/social_security/YEAR.json`
3. Create new JSON file in `netto/data/soli/YEAR.json`
4. Create new JSON file in `netto/data/pension_factors/YEAR.json`
5. Create new JSON file in `netto/data/deductions/YEAR.json`
6. Find relevant data from official sources (BMF, lohn-info.de)
7. Update JSON files with new year data
8. Supported years are discovered from the data files (`data_loader.SUPPORTED_YEARS`);
   every data directory needs a file for the new year, otherwise import fails
9. Add tests for new year
10. Verify calculations against official BMF calculators

**Data Validation**:
- All data is validated using Pydantic models in `data_loader.py`
- Invalid data will raise validation errors on import
- See `netto/data/README.md` for detailed data structure documentation

### Release Process

See `RELEASE.md` for detailed instructions.

**Quick Checklist**:
1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md`
3. Run tests locally
4. Build and verify: `python -m build && twine check dist/*`
5. Commit and push
6. Optional: test on TestPyPI (via GitHub Actions)
7. Push tag `vX.Y.Z` (must match `pyproject.toml`)
8. Automatic: tests, PyPI publish via trusted publishing, GitHub release with CHANGELOG notes

## Data Sources & References

### Official Sources
- **Tax Calculation Formulas**: [BMF Tarifhistorie](https://www.bmf-steuerrechner.de/Tarifhistorie_Steuerrechner.pdf)
- **Wage Tax Calculator**: [BMF Lohnsteuerrechner](https://www.bmf-steuerrechner.de/)
- **Social Security Deductible**: [Vorsorgepauschale](https://www.lohn-info.de/vorsorgepauschale.html)
- **Social Security Rates**: [Sozialversicherungsbeiträge](https://www.lohn-info.de/sozialversicherungsbeitraege2024.html)
- **Solidarity Tax**: [Solidaritätszuschlag](https://www.lohn-info.de/solizuschlag.html)

### Verification Tools
- [Taxable Income Calculator](https://udo-brechtel.de/mathe/est_gsv/reverse_zve_brutto.htm)
- BMF official calculators (various years)

### Important Tax Law Changes

**2021**: Major solidarity tax (Soli) reduction
- Changed from flat 5.5% to progressive phase-out
- Only affects high earners (>~60k single, >~120k married)
- Parameters: `start_taxable_income: 16956`, `start_fraction: 0.119`

**2022**: Nursing insurance extra rate increase
- Childless extra rate increased from 0.25% to 0.35%

**2023-2025**: Progressive basic allowance increases
- 2023: 10,908€
- 2024: 11,784€ (after the retroactive raise)
- 2025: 12,096€
- 2026: 12,348€

## Code Quality Standards

### Test Requirements
- All public functions must have tests
- Critical calculations should have verification tests against official calculators
- Edge cases must be covered (0, negative, very large values)
- Configuration combinations should be tested

### Documentation Requirements
- All public functions must have NumPy-style docstrings
- Include Examples section in docstrings
- Keep README.md up to date with supported years
- Update CHANGELOG.md for all releases

### Git Workflow
- **Main branch**: `master` (protected)
- **Feature branches**: `claude/feature-name-SESSION_ID`
- **Pre-commit hooks**: HIGHLY RECOMMENDED - install with `pre-commit install`
  - Automatically runs ruff linting and formatting before each commit
  - Prevents CI failures by catching issues locally
  - Ensures consistent code quality across all commits
- **Commit messages**: Conventional commits format
  - `feat:` for new features
  - `fix:` for bug fixes
  - `docs:` for documentation
  - `refactor:` for refactoring
  - `test:` for tests
  - `chore:` for maintenance
  - `style:` for code formatting/style changes

### CI/CD
- **Build Workflow** (`workflow.yml`): Runs on every push
  - Lint with ruff (`ruff check .`)
  - Format check with ruff (`ruff format --check .`)
  - Test on Python 3.10-3.14 with pytest
  - Upload coverage to Codecov
- **PyPI Publishing**:
  - TestPyPI: Manual trigger via GitHub Actions
  - PyPI: Automatic on pushing a `vX.Y.Z` tag (`publish.yml`), which also creates the GitHub release
  - Uses trusted publishing (OIDC, no API tokens)

## Troubleshooting

### Common Issues

**Issue**: Tests fail with import errors
**Solution**: Install package in development mode: `pip install -e .`

**Issue**: Tax calculations don't match official calculators
**Solution**:
1. Verify correct year is set in config
2. Check that all parameters match (married, church tax, etc.)
3. Verify const values for that year are complete
4. Check for rounding differences (netto rounds to 2 decimals)

**Issue**: Type errors with Python 3.10
**Solution**: Ensure using `from __future__ import annotations` or use `Union[X, Y]` instead of `X | Y`

**Issue**: ReadTheDocs build fails
**Solution**:
1. Create `.readthedocs.yml` (see above)
2. Verify `docs/requirements.txt` has all Sphinx dependencies
3. Test locally: `cd docs && make html`

## Contact & Credits

**Author**: Martin Klein (hi@martinklein.co)
**Repository**: https://github.com/0-k/netto
**Documentation**: https://netto.readthedocs.io/
**License**: MIT

## Quick Reference

### Key Functions
```python
from netto import calc_netto, calc_inverse_netto
from netto.config import TaxConfig

# Basic usage
net = calc_netto(50000)  # Uses defaults (2025, single, with church tax)

# Custom configuration
config = TaxConfig(year=2024, is_married=True, has_children=True, church_tax=0.0)
net = calc_netto(50000, config=config)

# Dual-income married couple (household net income)
net = calc_netto(80000, config=config, partner_salary=50000)

# Inverse calculation
gross = calc_inverse_netto(35000, config=config)

# With deductibles and verbose output
net = calc_netto(50000, deductibles=2000, verbose=True, config=config)
```

### Tax Year Support Matrix

| Year | Tax Curve | Social Security | Soli | Status |
|------|-----------|-----------------|------|--------|
| 2018 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2019 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2020 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2021 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2022 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2023 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2024 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2025 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2026 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Fully supported |
| 2027-2032 | 🔮 Forecast | 🔮 Forecast | 🔮 Forecast | 🔮 Estimates (`scripts/generate_forecast.py`) |

---

**Last Updated**: 2026-11-30 (for release 0.3.0)
**Document Version**: 1.5
