# Tax and Social Security Data

This directory contains all tax and social security data used by the netto calculator in JSON format.

## Directory Structure

```
netto/data/
├── tax_curves/          # Income tax curves by year
├── social_security/     # Social security rates by year
├── soli/                # Solidarity tax parameters by year
├── pension_factors/     # Pension deduction factors by year
├── deductions/          # Lump-sum deductions (Pauschbeträge) by year
├── children/            # Kindergeld, Kinderfreibetrag, single parent relief by year
└── README.md            # This file
```

Every directory holds one `YEAR.json` per supported year (2018-2032). The
`year` inside a file must match its file name, and a year must be present in
all six directories; both are checked at import.

## Data Format

### Tax Curves (`tax_curves/YEAR.json`)

Each file contains the progressive income tax brackets for a specific year:

```json
{
  "year": 2022,
  "brackets": {
    "0": {
      "step": 10347,
      "rate": 0.14,
      "const": null
    },
    "1": {
      "step": 14926,
      "rate": 0.2397,
      "const": [1088.67, 1400]
    },
    "2": {
      "step": 58596,
      "rate": 0.42,
      "const": [206.43, 2397, 869.32]
    },
    "3": {
      "step": 277826,
      "rate": 0.45,
      "const": [9336.45, 17671.20]
    }
  }
}
```

**Fields:**
- `year`: Tax year
- `brackets`: Four brackets (0-3) representing German progressive tax system
  - `step`: Upper end of the zone below this bracket in EUR (bracket 0: Grundfreibetrag; brackets 1-2: last euro of the progression zones; bracket 3: first euro taxed at the top rate)
  - `rate`: Tax rate for this bracket (as decimal, e.g., 0.14 = 14%)
  - `const`: Polynomial coefficients used in German tax formula
    - Bracket 0: `null` (no tax below basic allowance)
    - Bracket 1: `[a, b]` - 2 coefficients
    - Bracket 2: `[a, b, c]` - 3 coefficients
    - Bracket 3: `[a, b]` - 2 coefficients

### Social Security (`social_security/YEAR.json`)

Each file contains social security contribution limits and rates:

```json
{
  "year": 2022,
  "pension": {
    "limit": 84600,
    "rate": 0.093
  },
  "unemployment": {
    "limit": 84600,
    "rate": 0.012
  },
  "health": {
    "limit": 58050,
    "rate": 0.073,
    "extra": 0.013
  },
  "nursing": {
    "limit": 58050,
    "rate": 0.01525,
    "extra": 0.0035
  }
}
```

**Fields:**
- `year`: Tax year
- `pension/unemployment/health/nursing`: Contribution type
  - `limit`: Annual income limit in EUR (Beitragsbemessungsgrenze)
  - `rate`: Employee contribution rate (employer pays the same)
  - `extra` (health): Official average Zusatzbeitrag for the year (total;
    the employee pays half, in 2018 all of it - parity financing returned
    on 2019-01-01). Used when `TaxConfig.extra_health_insurance`
    is `None`; an explicit config value overrides it.
  - `extra` (nursing): Extra rate for childless individuals
    (Kinderlosenzuschlag)
  - `extra` is required for `health` and `nursing`; a file without it is
    rejected at import with an error naming the file and the field
  - Mid-year changes are entered as the yearly average: 2023 nursing is
    the mean of 1.525 % / 0.35 % (January-June) and 1.7 % / 0.6 % (from July)

### Solidarity Tax (`soli/YEAR.json`)

Each file contains solidarity tax (Solidaritätszuschlag) parameters for a specific year:

```json
{
  "year": 2022,
  "start_taxable_income": 16956,
  "start_fraction": 0.119,
  "end_rate": 0.055
}
```

**Fields:**
- `year`: Tax year
- `start_taxable_income`: Income threshold in EUR where soli starts
- `start_fraction`: Fraction used for progressive phase-in
- `end_rate`: Maximum soli rate (5.5%)

**Important Change in 2021:** Solidarity tax was significantly reduced. Before 2021, it applied to most taxpayers. From 2021 onward, it only affects high earners through a progressive phase-in mechanism.

### Pension Correction Factors (`pension_factors/YEAR.json`)

Each file contains pension deduction factor for West Germany for a specific year:

```json
{
  "year": 2022,
  "factor": 0.88
}
```

**Fields:**
- `year`: Tax year
- `factor`: Pension deduction factor (0.0 to 1.0)

**Note:** These factors increased by 4 percentage points per year until the
Jahressteuergesetz 2022 brought full deductibility (1.0) forward to 2023
(originally scheduled for 2025).

### Lump-Sum Deductions (`deductions/YEAR.json`)

Each file contains the lump-sum deductions (Pauschbeträge) for a specific year:

```json
{
  "year": 2022,
  "werbungskosten_pauschbetrag": 1200,
  "sonderausgaben_pauschbetrag": 36
}
```

**Fields:**
- `year`: Tax year
- `werbungskosten_pauschbetrag`: Employee lump-sum deduction
  (Arbeitnehmer-Pauschbetrag) in EUR, granted per earner
  - 2018-2021: 1,000 €
  - 2022: 1,200 € (Steuerentlastungsgesetz 2022)
  - 2023 onwards: 1,230 €
- `sonderausgaben_pauschbetrag`: Special expenses lump sum in EUR per person
  (36 €, doubled to 72 € for jointly assessed couples)

### Child Benefits (`children/YEAR.json`)

Each file contains the yearly child benefit amounts for a specific year:

```json
{
  "year": 2026,
  "kindergeld_per_child": 3108,
  "kinderfreibetrag_per_child": 9756,
  "entlastungsbetrag_alleinerziehende": 4260,
  "entlastungsbetrag_alleinerziehende_per_additional_child": 240
}
```

**Fields:**
- `year`: Tax year
- `kindergeld_per_child`: Yearly Kindergeld in EUR at the first/second-child
  rate (mid-year changes are averaged in, e.g. 2019). Simplifications:
  before 2023 the third and further children received slightly more; one-off
  Corona-Kinderboni (2020-2022) are not included.
- `kinderfreibetrag_per_child`: Yearly child allowance in EUR for **both
  parents combined**, including the BEA allowance (Betreuungs-, Erziehungs-
  und Ausbildungsbedarf: 2,640 € until 2020, 2,928 € since 2021). Single
  parents receive half. The 2022 and 2024 values include the retroactive
  raises.
- `entlastungsbetrag_alleinerziehende`: Yearly relief for single parents
  with one child in EUR (§ 24b Abs. 2 S. 1 EStG), deducted from the income
  when `TaxConfig.single_parent` is set
  - 2018-2019: 1,908 €
  - 2020-2022: 4,008 € (raised for 2020/2021 by the Zweites
    Corona-Steuerhilfegesetz, made permanent by the Jahressteuergesetz 2020)
  - 2023 onwards: 4,260 € (Jahressteuergesetz 2022)
- `entlastungsbetrag_alleinerziehende_per_additional_child`: Increase for
  the second and every further child (§ 24b Abs. 2 S. 2 EStG; 240 €)

## Data Sources

All data should be sourced from official German government sources:

- **Tax formulas:** [BMF Tarifhistorie](https://www.bmf-steuerrechner.de/Tarifhistorie_Steuerrechner.pdf)
- **Tax calculators:** [BMF Lohnsteuerrechner](https://www.bmf-steuerrechner.de/)
- **Social security rates:** [Sozialversicherungsbeiträge](https://www.lohn-info.de/sozialversicherungsbeitraege2024.html)
- **Soli:** [Solidaritätszuschlag](https://www.lohn-info.de/solizuschlag.html)

## Validation

All JSON data is validated using Pydantic models defined in `netto/data_loader.py`. The validation ensures:

- Correct data types (floats, integers, arrays)
- Proper value ranges (e.g., rates between 0 and 1)
- Required fields are present
- Structural integrity (e.g., exactly 4 tax brackets)

## Adding New Years

To add tax data for a new year:

1. **Create tax curve file:** `tax_curves/YEAR.json`
   - Source data from BMF Tarifhistorie
   - Calculate `const` polynomial coefficients from official formulas

2. **Create social security file:** `social_security/YEAR.json`
   - Source limits (Beitragsbemessungsgrenzen) from official sources
   - Source rates from official announcements

3. **Create soli file:** `soli/YEAR.json`
   - Add year entry with updated thresholds

4. **Create pension factor file:** `pension_factors/YEAR.json`
   - Add year entry with factor (1.0 since 2023)

5. **Create deductions file:** `deductions/YEAR.json`
   - Add year entry with the current Pauschbeträge

6. **Create child benefits file:** `children/YEAR.json`
   - Add year entry with Kindergeld, Kinderfreibetrag (incl. BEA) and the
     Entlastungsbetrag für Alleinerziehende

7. **No code change is needed for the year range:** the supported years are
   discovered from the data files (`data_loader.SUPPORTED_YEARS`). The year
   must have a file in all six directories, otherwise the import fails.
   When replacing a forecast year, also raise `BASE_YEAR` (or
   `SOCIAL_SECURITY_BASE_YEAR`) in `scripts/generate_forecast.py`.

8. **Run tests:**
   - Verify calculations against official BMF calculator
   - Add test cases for new year

## Maintenance

- Data files are version controlled separately for easy auditing
- Each change should reference the official source
- Use conventional commit format: `data: update 2024 social security rates`
- Verify calculations against official calculators before committing

## Forecast Years (2027-2032)

The data files for 2027-2032 are **estimates for planning purposes**, generated
by `scripts/generate_forecast.py` from the enacted 2026 values. Exception:
`social_security/2027.json` holds the 2027 contribution ceilings
(106,200 € pension/unemployment, 76,500 € health/nursing) and the average
Zusatzbeitrag (2.9%) per the cabinet draft of 2026-10-07 (Bundesrat consent pending) — verify against the final Sozialversicherungsrechengrößen-Verordnung 2027 and the law enacting the extraordinary health-ceiling step. Its contribution rates are
unchanged from 2026; pending nursing care reforms are not included. The
2027 income tax tariff, soli, child benefits and Pauschbeträge remain
forecasts until the Einkommensteuerreformgesetz 2027 is enacted.

> **TODO — verify `social_security/2027.json` before treating it as final.**
> None of the following has been checked against a promulgated source:
>
> 1. **Health/nursing ceiling 76,500 €** (2026: 69,750 €, i.e. +9.7 % while
>    the pension ceiling rises by +4.7 %). The regular wage indexation
>    cannot produce this step; it needs a separate law. Find that law, cite
>    it here (name, date, Bundesgesetzblatt reference) and confirm the
>    amount, or replace the value with the regularly indexed ceiling.
> 2. **Pension/unemployment ceiling 106,200 €** (2026: 101,400 €): confirm
>    against the Sozialversicherungsrechengrößen-Verordnung 2027 as
>    promulgated in the Bundesgesetzblatt after the Bundesrat's consent.
> 3. **Average Zusatzbeitrag 2.9 %**: confirm against the announcement of
>    the Federal Ministry of Health in the Bundesanzeiger (§ 242a SGB V) and
>    cite it here.
> 4. **Contribution rates** (pension 18.6 %, unemployment 2.6 %, health
>    14.6 %, nursing 3.6 % with a 0.6 % childless surcharge): assumed
>    unchanged from 2026; confirm that no 2027 change was enacted.
> 5. Once verified, re-run `scripts/generate_forecast.py` if any value
>    changed (2028-2032 are extrapolated from this file) and update the
>    wording in this file, `README.md`, `CHANGELOG.md` and `CLAUDE.md`.

Assumptions:

- **Tax brackets and soli threshold**: indexed by 2% per year (matching recent
  inflation-adjustment laws); the top bracket boundary stays frozen at
  277,826 € as it has been since 2022. Polynomial coefficients are derived
  exactly from the bracket boundaries.
- **Contribution ceilings** (Beitragsbemessungsgrenzen): from 2028, +3% per
  year on the 2027 values of the cabinet draft (long-run wage growth),
  rounded to the official grid.
- **Pension rate**: follows the official Rentenversicherungsbericht projection
  (stable 18.6% until 2027, rising to ~20% by the early 2030s).
- **Nursing rate**: moderate increases reflecting projected financing gaps
  (3.6% → 4.0% total by 2030).
- **Average health Zusatzbeitrag**: keeps rising by 0.1 percentage points per
  year from 2028 (2.9% in 2026 and 2027 → 3.4% by 2032).
- **Health base (14.6%) and unemployment (2.6%) rates, Pauschbeträge**: flat.
- **Kindergeld and Kinderfreibetrag**: indexed by 2% per year, rounded so
  monthly amounts stay whole euros.
- **Entlastungsbetrag für Alleinerziehende**: flat at 4,260 € + 240 € (it is
  not indexed; unchanged since 2023).

To change assumptions, edit the constants at the top of
`scripts/generate_forecast.py` and re-run it. Replace forecast files with
official values as they are enacted.

## Current Status

| Year | Tax Curve | Social Security | Soli | Pension Factor | Deductions | Status |
|------|-----------|-----------------|------|----------------|------------|--------|
| 2018-2025 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Complete | Fully supported |
| 2026 | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Complete | ✅ Complete | Enacted law |
| 2027 | 🔮 Forecast | 🔶 Cabinet draft of 2026-10-07, unverified (see TODO above) | 🔮 Forecast | 🔮 Forecast | 🔮 Forecast | Tax side estimated |
| 2028-2032 | 🔮 Forecast | 🔮 Forecast | 🔮 Forecast | 🔮 Forecast | 🔮 Forecast | Estimates (see above) |
