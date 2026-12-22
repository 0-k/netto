# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- **2027 nursing care insurance**: the surcharge for childless employees
  (Kinderlosenzuschlag) is 0.9 % instead of 0.6 % from 2027
  (Pflegeneuordnungsgesetz, passed by the Bundestag on 2026-12-11 and the
  Bundesrat on 2026-12-18). The 2028-2032 forecasts carry it forward. Net
  income of childless employees in 2027-2032 is lower by 0.3 % of the gross
  salary up to the contribution ceiling.
- The 2027 contribution ceilings (106,200 / 76,500 EUR) and the average
  Zusatzbeitrag (2.9 %) are confirmed: the Bundesrat consented to the
  Sozialversicherungsrechengrößen-Verordnung 2027 on 2026-11-20. Sources in
  `netto/data/README.md`.

## [0.3.0] - 2026-11-30

### Added
- **Exception hierarchy** (`netto.exceptions`, exported from the package
  root): `NettoError` with `UnsupportedTaxYear`, `InvalidSalary` and
  `InvalidConfiguration`. All three also derive from `ValueError`, so
  existing `except ValueError` code keeps working.
- `InvalidInputType` (a `NettoError` and a `TypeError`) is raised for
  arguments of the wrong type, so `except NettoError` now catches every
  input error of the library; `except TypeError` keeps working.
- **Entlastungsbetrag für Alleinerziehende (§ 24b EStG)**: opt-in
  `TaxConfig(single_parent=True)` deducts 4,260 EUR plus 240 EUR per further
  child from the income (4,008 EUR for 2020-2022, 1,908 EUR for 2018-2019).
  It defaults to `False`, because not every unmarried parent qualifies, and
  requires `is_married=False` and `num_children > 0`. Amounts live in
  `netto/data/children/{year}.json`; new helper `calc_single_parent_relief`.
- Reference tests with values derived by hand from the statutory tariff
  formulas (§ 32a EStG, 2024-2026, every zone, basic and splitting tariff)
  and the soli exemption threshold and Milderungszone.
- README section on scope and limitations (yearly assessment vs. tax
  classes, non-cash benefits, single parents, accuracy of about 1 EUR, the
  Saxony nursing care split).
- CI builds the wheel and smoke-tests it outside the source tree; it also
  runs on pull requests, and the publish workflows run lint and tests
  before building.

### Changed
- **`TaxConfig` is immutable** (frozen dataclass). Assigning to a field
  (`config.num_children = 2`) now raises `dataclasses.FrozenInstanceError`;
  it used to leave the derived `has_children` stale and skipped validation
  (`config.year = 2050` ended in a bare `KeyError`). Use
  `dataclasses.replace(config, num_children=2)` instead. Configurations are
  hashable now.
- **Deductible health insurance contribution**: the Krankengeld share is
  now 4 % of the contribution as in the assessment (§ 10 Abs. 1 Nr. 3 S. 4
  EStG) instead of a flat 0.3 percentage points of the salary (the reduced
  contribution rate of the wage tax Vorsorgepauschale). The deduction gets
  slightly smaller, so `calc_netto` results drop by up to about 20 EUR per
  year and earner for 2018-2026 with the default 9 % church tax (e.g.
  50,000 EUR in 2025: 31,674.40 -> 31,667.18).
- **`calc_income_tax` follows § 32a EStG to the letter**: the taxable
  income and the resulting tax are rounded down to full euros (the income
  used to be rounded commercially and the tax not at all), and 277,826 EUR
  is the first euro of the 45 % zone. `calc_netto` is unaffected: it keeps
  using the unrounded `calc_income_tax_by_integration`.
- `calc_netto` / `calc_inverse_netto` reject non-finite amounts (NaN,
  infinity) with `InvalidSalary` and non-numeric ones with `InvalidInputType`
  (a `TypeError`) instead of failing deep inside the calculation with an
  unrelated error.
- `calc_inverse_netto` rejects a negative `desired_netto` with a fitting
  message (it used to claim the target was "already reached by the partner
  salary").
- `TaxConfig` requires `church_tax` and `extra_health_insurance` to be
  numeric fractions between 0 and 1, catching `church_tax=9` (meant as 9 %),
  and no longer accepts `year=True`.
- The social security data files must give `extra` for health (average
  Zusatzbeitrag) and nursing (childless surcharge); invalid data files are
  reported with their path. The data models no longer cap the year at 2035
  (supported years are the years with data files).
- The bundled data is located with `importlib.resources`
  (`data_loader.DATA_DIR` is a `Traversable`), so the package also works
  from a zip archive.
- The data loader checks that the `year` inside a data file matches its file
  name, that tax bracket steps increase, and that each bracket has the
  expected number of coefficients.
- `load_social_security` raises `FileNotFoundError` for every missing year
  like the other loaders (was `NotImplementedError` from 2033 on).
- 2026 is documented as enacted law rather than preliminary.
- **2027 social security**: contribution ceilings (106,200 EUR
  pension/unemployment, 76,500 EUR health/nursing) and average Zusatzbeitrag
  (2.9 %) per the cabinet draft of 2026-10-07 (Bundesrat consent pending) —
  verify against the final Sozialversicherungsrechengrößen-Verordnung 2027
  and the law enacting the extraordinary health-ceiling step — replace
  the forecast (104,400 / 71,850 / 3.0 %). The values are unverified; see
  the TODO in `netto/data/README.md`. The 2028-2032 forecasts are
  re-extrapolated from them (`SOCIAL_SECURITY_BASE_YEAR` in
  `scripts/generate_forecast.py`), so ceilings are higher and the
  Zusatzbeitrag path 0.1 pp lower than before. The 2027 tax side stays a
  forecast.

### Fixed
- NumPy scalars (`np.int64(50000)`, `np.float32(5e4)`) and other real
  number types are accepted as amounts and rates again; the stricter input
  validation had rejected everything but `int` and `float`. Amounts are
  converted to `float`, so the arithmetic stays in double precision.
- Data README: "Adding New Years" no longer asks for a year range update in
  `config.py` (years are discovered from the data files) and states the
  pension factor correctly (1.0 since 2023).
- Social security helpers (`calc_insurance_*`) returned negative
  contributions for a negative salary; they now return 0.
- 2021 top-rate step is 274,613 EUR (first euro taxed at 45 %), consistent
  with all other years (was 274,612; a 3 cent effect at that one income).
- Stale documentation: README claimed support only up to 2026 and Pydantic
  configuration; Grundfreibetrag values in `CLAUDE.md`; data README tree.

## [0.2.0] - 2026-11-11

### Added
- **Progressionsvorbehalt (§ 32b EStG)**: new `progression_income`
  argument to `calc_netto` for tax-free replacement benefits (Elterngeld,
  Krankengeld, ALG I). They are not added to the result but raise the tax
  rate on the taxable income (average rate at zvE + benefits, applied to
  zvE), including inside the Günstigerprüfung. New helper
  `calc_income_tax_with_progression`. Without it, net income in a year
  with Elterngeld was overstated.
- `netto.__version__`.
- **Kindergeld and Kinderfreibetrag with Günstigerprüfung**: New
  `num_children` field on `TaxConfig`. When set, `calc_netto` includes the
  yearly Kindergeld in the result and applies the per-child
  Günstigerprüfung (§ 31 EStG): if the Kinderfreibetrag (incl. BEA) yields
  more tax relief than the Kindergeld, the allowance is deducted and the
  Kindergeld added back to the tax. Solidarity surcharge and church tax are
  always computed on the fictitious income tax with all child allowances
  deducted (§ 3 SolzG, § 51a EStG). Official amounts 2018-2026 in
  `netto/data/children/{year}.json` (2027-2032 forecast); new public helpers
  `calc_kindergeld`, `calc_child_allowance_per_child`,
  `apply_guenstigerpruefung`. Simplifications: first/second-child Kindergeld
  rate for all children, no Corona-Kinderboni, single parents get half the
  allowance without Übertragung
- **Year-aware health Zusatzbeitrag**: The official average Zusatzbeitrag now
  lives in the social security data files (1.0% in 2018 up to 2.9% in 2026,
  forecast to 3.5% by 2032). `TaxConfig.extra_health_insurance` defaults to
  `None`, meaning "use the year's official average"; set it explicitly to
  match a specific Krankenkasse. Previously a flat 2.5% default was applied
  to every year, overstating health contributions for 2018-2024
- **Forecast data for 2027-2032**: All data categories extended with estimates
  for planning purposes, generated by the new `scripts/generate_forecast.py`
  (documented assumptions: 2%/year tax bracket indexation with frozen top
  bracket, 3%/year contribution ceiling growth, pension/nursing rate paths
  from official projections; see `netto/data/README.md`)
- **Dual-income households**: New `partner_salary` parameter on `calc_netto` and
  `calc_inverse_netto` for jointly assessed couples where both partners work
  - Income tax is assessed jointly (Ehegattensplitting) on the combined income
  - Social security contributions are calculated per person against the
    individual contribution ceilings (Beitragsbemessungsgrenzen)
  - Each earner receives their own Werbungskosten-Pauschbetrag
  - `calc_inverse_netto` solves for the primary salary with the partner salary fixed
- **Lump-sum deductions data**: New `netto/data/deductions/{year}.json` files with
  year-specific Werbungskosten-Pauschbetrag (1,000 € until 2021, 1,200 € in 2022,
  1,230 € since 2023) and Sonderausgaben-Pauschbetrag, validated via the new
  `Deductions` Pydantic model
- **Tax year 2026 support**: Added preliminary tax data for 2026
  - Income tax brackets with estimated values
  - Social security rates and contribution limits
  - Solidarity tax parameters
  - Pension correction factors
- **Pre-commit hooks**: Added `.pre-commit-config.yaml` for automatic code quality checks
  - Runs ruff linting with auto-fix before each commit
  - Runs ruff formatting before each commit
  - Prevents CI failures by catching issues locally
  - Added `pre-commit` to development dependencies
- **TaxConfig dataclass**: New `TaxConfig` dataclass for explicit, type-safe configuration
  - Replaces environment variable-based configuration
  - Provides validation in `__post_init__`
  - Supports year (2018-2026), has_children, is_married, extra_health_insurance, church_tax
- **Data validation with Pydantic**: All tax and social security data now validated using Pydantic models
- **ReadTheDocs configuration**: Added `.readthedocs.yml` for proper documentation building
- **MANIFEST.in**: Ensures data files are included in package distribution
- **Comprehensive project documentation**: Added `CLAUDE.md` with detailed project guide for developers
- **Data directory structure**: Tax data now organized in JSON files for better maintainability:
  - `netto/data/tax_curves/{year}.json` - Income tax brackets (2018-2026)
  - `netto/data/social_security/{year}.json` - Social security rates (2018-2026)
  - `netto/data/soli/{year}.json` - Solidarity tax parameters (2018-2026)
  - `netto/data/pension_factors/{year}.json` - Pension correction factors (2018-2026)
  - `netto/data/README.md` - Documentation for tax data structure and sources
- **Data loader module**: New `netto.data_loader` module with:
  - Pydantic models: `TaxCurve`, `SocialSecurity`, `SoliCurve`, `PensionFactor`
  - Validation functions for all data types
  - Module-level variables for easy import
- **Dependencies**: Added `pydantic>=2.0` for data validation
- **Type hints**: Added throughout the codebase for better IDE support
- **Explicit public API**: Defined `__all__` in `__init__.py`

### Changed
- Tax data ships inside the package (`netto/data/`), so the wheel does not
  install a top-level `data` folder into `site-packages`.
- Packaging metadata: SPDX license expression, Python version classifiers.
- `calc_netto` raises `ValueError` for a negative `salary` or negative
  `deductibles` instead of returning a meaningless result.
- `calc_inverse_netto` raises `ValueError` whenever the target is below the
  net income at zero salary (partner salary and/or Kindergeld), not only
  with a `partner_salary`; previously it could return a negative gross.
  It gained a `progression_income` argument and returns `0.0` for a target
  equal to the net income at zero salary.
- `calc_income_tax_with_progression` is exported from the package root.
- Supported years are discovered from the files in `netto/data/`
  (`data_loader.SUPPORTED_YEARS`); a year missing from one data directory
  now fails at import with a message naming it instead of a `KeyError`
  during calculation.
- `scripts/generate_forecast.py` extrapolates from a configurable
  `BASE_YEAR`, reads all base values from that year's files and only writes
  later years, so enacted data is no longer overwritten on a re-run.
- **Code Quality Tools**: Migrated from Black, isort, and Flake8 to Ruff
  - Single, faster tool for formatting and linting
  - Configuration in `pyproject.toml`
  - Line length set to 88 (Black-compatible, industry standard)
  - Updated CI workflow to use Ruff
  - Updated development dependencies in `requirements-dev.txt`
  - Applied ruff formatting and linting fixes across entire codebase
- **README.md**: Completely redesigned for better usability
  - Added comprehensive feature list
  - Added installation instructions
  - Added quick start examples (basic, custom config, with deductibles)
  - Added configuration reference table
  - Added development setup instructions
  - Added code quality commands using Ruff
  - Updated badge from "Code style: black" to Ruff badge
- **CLAUDE.md**: Updated project documentation
  - Updated project structure to reflect `netto/data/` directory instead of `const.py`
  - Updated Code Style section to mention Ruff instead of Black/Flake8
  - Updated Testing section to reflect pytest migration (completed)
  - Updated Linting and Formatting section with Ruff commands
  - Updated Updating Tax Data section to reflect new JSON-based workflow
  - Updated CI/CD section to mention Ruff
  - Moved completed tasks to "Completed Tasks" section
  - Updated Tax Year Support Matrix (2018-2026 now fully supported)
- **BREAKING**: Configuration system completely refactored:
  - Environment variable support removed (`NETTO_YEAR`, etc. no longer work)
  - All functions now accept optional `config: TaxConfig` parameter
  - Defaults to `TaxConfig()` with sensible defaults (year=2025, single, no church tax)
  - No more global state or hidden configuration
- **BREAKING**: Refactored data storage from hardcoded Python dictionaries to validated JSON files
- **BREAKING**: Removed `netto.const` module - import from `netto.data_loader` instead
- **BREAKING**: Python 3.10+ required (was 3.8+)
- **Version**: Updated from 0.1.x to 0.2.0
- **Copyright years**: Updated to 2025 in LICENSE, README.md, and documentation
- **Documentation version**: Updated Sphinx docs to version 0.2.0
- **Supported tax years**: Updated README to reflect 2018-2026 support
- **Package configuration**: Added explicit package discovery in `pyproject.toml`
- **Dependencies**: Now declared in `pyproject.toml` (scipy, pydantic>=2.0)
- **Documentation dependencies**: Updated `docs/requirements.txt` with missing packages
- **Default year**: Updated default year from 2022 to 2025
- **Health insurance rate**: Updated default extra health insurance rate from 1.4% to 2.5%

### Removed
- **Development Dependencies**: Removed Black, isort, and Twine from `requirements-dev.txt`
  - Replaced with Ruff for formatting and linting
  - Twine removed as it's not needed for modern PyPI publishing workflow
- **BREAKING**: Environment variable configuration support (no more `NETTO_YEAR`, `NETTO_MARRIED`, etc.)
- **BREAKING**: `load_config_from_env()` function removed
- **BREAKING**: `get_default_config()` function removed
- **BREAKING**: Global configuration state removed
- **BREAKING**: `netto/const.py` module (replaced by `netto/data_loader.py`)
- **TODO list**: Removed from README.md (moved to CLAUDE.md for internal tracking)

### Fixed
- **`calc_inverse_netto` convergence**: replaced the secant method, which
  failed with `RuntimeError` for ordinary targets (e.g. 30,000 with the
  default config) because net income is a step function, with a bracketing
  root finder. The dual-income starting guess is gone with it.
- **Income tax near bracket boundaries**: `calc_income_tax_by_integration`
  integrates the piecewise linear marginal rate exactly instead of by
  numerical quadrature, which skipped slivers next to the Grundfreibetrag
  and the top-rate step (a 1 EUR raise could lower net income by several
  euros; errors up to ~20 EUR at high incomes). No more
  `IntegrationWarning`, and `calc_netto` is much faster.
- **`calc_social_security_by_integration`** was wrong above the
  contribution ceilings; each rate is now integrated up to its ceiling.
- **2024 Kinderfreibetrag**: 9,540 EUR (6,612 + 2,928 BEA) including the
  retroactive raise, was 9,312.
- **2023 Pflegeversicherung**: rate and childless surcharge are the yearly
  average of the January-June (1.525 % / 0.35 %) and July-December
  (1.7 % / 0.6 %) values instead of the first-half values.
- **2018 health Zusatzbeitrag**: paid by the employee alone (parity
  financing only returned in 2019), was halved.
- **Pflegeversicherung child discount** (§ 55 Abs. 3 SGB XI, from
  2023-07): members with two or more children under 25 pay 0.25 pp less per
  child from the 2nd to the 5th (half the effect in 2023). Uses
  `num_children`; previously ignored, understating net pay for families.
- **Pension deduction factors 2023/2024**: Corrected from 0.92/0.96 to 1.0 —
  the Jahressteuergesetz 2022 made pension contributions fully deductible from
  2023 (the library previously overstated taxes for 2023/2024 by roughly
  100-250 €/year for typical salaries)
- **2026 tax curve coefficients**: Filled in the missing polynomial `const`
  values from the Steuerfortentwicklungsgesetz; the exact-formula method
  (`calc_income_tax`) previously crashed for 2026
- **Solidarity tax for married couples**: The soli exemption threshold (Freigrenze)
  is now doubled for jointly assessed couples. Previously, married couples were
  charged up to ~2,200 €/year too much soli in the mid-to-high income range
- **Year-specific lump-sum deductions**: `calc_taxable_income` no longer hardcodes
  the 2022 Werbungskosten-Pauschbetrag (1,200 €) for all years, and the
  Sonderausgaben-Pauschbetrag is doubled for married couples (72 € instead of 36 €)
- **Married income tax via exact formula**: `calc_income_tax` now applies the
  splitting tariff (2 × tax(income/2)) for married couples, consistent with
  `calc_income_tax_by_integration`
- **Test rounding tolerance**: Adjusted test assertions to use appropriate rounding tolerance for floating-point comparisons
- **Tax curve polynomial coefficients**: Added missing coefficients and corrected bracket boundaries for 2021-2025
- **ReadTheDocs build**: Fixed setuptools package discovery error
- **Documentation builds**: Added missing Sphinx dependencies (sphinx>=5.0, sphinx-rtd-theme)
- **Variable shadowing**: Fixed `UnboundLocalError` in `taxes_income.py`
- **Import paths**: Updated all modules to import from `data_loader` instead of `const`

### Technical Improvements
- **Better maintainability**: Tax data in JSON files vs. hardcoded Python
- **Schema validation**: Pydantic ensures data integrity
- **Clearer git history**: Individual yearly files make changes easier to review
- **Easier auditing**: JSON files can be compared against official sources
- **Scalability**: Simple to add new tax years (just create new JSON files)
- **Separation of concerns**: Data separated from code

### Migration Guide for 0.2.0
**1. Configuration Changes:**

```python
# OLD (0.1.x) - Environment variables
import os

os.environ["NETTO_YEAR"] = "2024"
os.environ["NETTO_MARRIED"] = "1"
from netto import calc_netto

calc_netto(50000)  # Used env vars

# NEW (0.2.0) - Explicit TaxConfig
from netto import calc_netto, TaxConfig

# Use defaults
calc_netto(50000)  # year=2022, single, no church tax

# Or explicit config
config = TaxConfig(year=2024, is_married=True)
calc_netto(50000, config=config)
```

**2. Internal imports (if you were using them):**

```python
# OLD (0.1.x) - No longer works
from netto.const import __tax_curve, __social_security_curve

# NEW (0.2.0) - Import from data_loader
from netto.data_loader import tax_curve, social_security_curve
```

**3. Python version requirement:**
- Minimum Python version is now 3.10 (was 3.8)

## [0.1.0] - 2023-05-19

### Added
- Initial release
- Calculate net income from gross salary (`calc_netto`)
- Calculate required gross salary for desired net income (`calc_inverse_netto`)
- Support for married couples (doubles tax brackets)
- Support for children (affects nursing insurance)
- Optional church tax
- Public health and pension insurance
- West-German pension deduction
- Tax years 2018-2024 support

[0.3.0]: https://github.com/0-k/netto/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/0-k/netto/releases/tag/v0.2.0
[0.1.0]: https://github.com/0-k/netto/releases/tag/v0.1.0
