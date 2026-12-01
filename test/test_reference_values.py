"""
Reference values derived by hand from the wording of the law.

The expected numbers in this file are NOT produced by netto: they were
computed with exact decimal arithmetic from the tariff formulas printed in
§ 32a Abs. 1 EStG and the thresholds of § 3 and § 4 SolzG for the respective
year, so they also guard the coefficients in ``netto/data``.

§ 32a Abs. 1 EStG (x = taxable income rounded down to full euros,
y = (x - Grundfreibetrag) / 10000, z = (x - end of zone 2) / 10000; the tax
is rounded down to full euros):

2024  up to 11,784: 0 | up to 17,005: (954.80 y + 1400) y
      up to 66,760: (181.19 z + 2397) z + 991.21
      up to 277,825: 0.42 x - 10,636.31 | from 277,826: 0.45 x - 18,971.06
2025  up to 12,096: 0 | up to 17,443: (932.30 y + 1400) y
      up to 68,480: (176.64 z + 2397) z + 1,015.13
      up to 277,825: 0.42 x - 10,911.92 | from 277,826: 0.45 x - 19,246.67
2026  up to 12,348: 0 | up to 17,799: (914.51 y + 1400) y
      up to 69,878: (173.10 z + 2397) z + 1,034.87
      up to 277,825: 0.42 x - 11,135.63 | from 277,826: 0.45 x - 19,470.38

Worked example, 2025, x = 40,000: z = 2.2557,
(176.64 * 2.2557 + 2397) * 2.2557 + 1015.13 = 7320.82 -> 7,320 EUR.
"""

import pytest

from netto import TaxConfig, calc_income_tax, calc_soli

# (year, taxable income, income tax) - basic tariff, every zone and boundary
BASIC_TARIFF = [
    # 2024
    (2024, 11784, 0),  # zone 1: Grundfreibetrag
    (2024, 11785, 0),  # zone 2 starts: 0.14 EUR, rounded down
    (2024, 15000, 548),  # zone 2: 548.99
    (2024, 17005, 991),  # last euro of zone 2
    (2024, 17006, 991),  # first euro of zone 3
    (2024, 40000, 7461),  # zone 3: 7461.19
    (2024, 66760, 17402),  # last euro of zone 3
    (2024, 66761, 17403),  # first euro of zone 4 (42 %)
    (2024, 100000, 31363),  # zone 4: 31363.69
    (2024, 277825, 106050),  # last euro of zone 4
    (2024, 277826, 106050),  # first euro of zone 5 (45 %)
    (2024, 300000, 116028),  # zone 5: 116028.94
    # 2025
    (2025, 12096, 0),
    (2025, 12097, 0),
    (2025, 15000, 485),  # 485.18
    (2025, 17443, 1015),
    (2025, 17444, 1015),
    (2025, 40000, 7320),  # 7320.82
    (2025, 68480, 17849),
    (2025, 68481, 17850),
    (2025, 100000, 31088),  # 31088.08
    (2025, 277825, 105774),
    (2025, 277826, 105775),
    (2025, 300000, 115753),  # 115753.33
    # 2026
    (2026, 12348, 0),
    (2026, 12349, 0),
    (2026, 15000, 435),  # 435.60
    (2026, 17799, 1034),
    (2026, 17800, 1035),
    (2026, 40000, 7209),  # 7209.63
    (2026, 69878, 18213),
    (2026, 69879, 18213),
    (2026, 100000, 30864),  # 30864.37
    (2026, 277825, 105550),
    (2026, 277826, 105551),
    (2026, 300000, 115529),  # 115529.62
]

# (year, joint taxable income, income tax) - splitting tariff (§ 32a Abs. 5):
# twice the rounded-down tax on half the joint taxable income
SPLITTING_TARIFF = [
    (2024, 23568, 0),  # twice the Grundfreibetrag
    (2024, 30001, 1096),  # 2 * T(15000) = 2 * 548
    (2024, 80000, 14922),  # 2 * T(40000) = 2 * 7461
    (2024, 80001, 14922),  # the half is rounded down to 40000
    (2024, 200000, 62726),  # 2 * T(100000)
    (2024, 600000, 232056),  # 2 * T(300000)
    (2025, 24192, 0),
    (2025, 30001, 970),
    (2025, 80000, 14640),
    (2025, 80001, 14640),
    (2025, 200000, 62176),
    (2025, 600000, 231506),
    (2026, 24696, 0),
    (2026, 30001, 870),
    (2026, 80000, 14418),
    (2026, 80001, 14418),
    (2026, 200000, 61728),
    (2026, 600000, 231058),
]


@pytest.mark.parametrize("year,taxable_income,expected", BASIC_TARIFF)
def test_basic_tariff_matches_statutory_formula(year, taxable_income, expected):
    result = calc_income_tax(taxable_income, TaxConfig(year=year))
    assert result == expected
    assert isinstance(result, float)


@pytest.mark.parametrize("year,taxable_income,expected", SPLITTING_TARIFF)
def test_splitting_tariff_matches_statutory_formula(year, taxable_income, expected):
    config = TaxConfig(year=year, is_married=True)
    assert calc_income_tax(taxable_income, config) == expected


def test_income_tax_is_floored_not_rounded():
    """§ 32a Abs. 1 S. 6 EStG: the tax is rounded DOWN to full euros."""
    # 2024, 15,000 EUR: 548.99 by the formula - round() would give 549
    assert calc_income_tax(15000, TaxConfig(year=2024)) == 548
    # 2025, 40,000 EUR: 7320.82
    assert calc_income_tax(40000, TaxConfig(year=2025)) == 7320


def test_taxable_income_is_floored_before_the_tariff():
    """§ 32a Abs. 1 S. 1 EStG: the taxable income is rounded DOWN first."""
    config = TaxConfig(year=2025)
    assert calc_income_tax(40000.99, config) == calc_income_tax(40000, config)
    # 68,480.60 belongs to zone 3 (17,849), not to zone 4 (17,850)
    assert calc_income_tax(68480.6, config) == 17849


# Soli exemption threshold (Freigrenze, § 3 Abs. 3 SolzG) on the income tax
SOLI_THRESHOLD = {2024: 18130, 2025: 19950, 2026: 20350}


@pytest.mark.parametrize("year,threshold", SOLI_THRESHOLD.items())
def test_soli_threshold_and_milderungszone(year, threshold):
    """No soli up to the threshold, then 11.9 % of the excess (§ 4 S. 2
    SolzG) until that reaches the regular 5.5 % of the income tax."""
    config = TaxConfig(year=year)
    assert calc_soli(threshold - 1, config) == 0
    assert calc_soli(threshold, config) == 0
    assert calc_soli(threshold + 100, config) == 11.90
    assert calc_soli(threshold + 1000, config) == 119.00
    # The Milderungszone ends where 0.119 * (t - F) = 0.055 * t,
    # i.e. at t = F * 0.119 / 0.064 = F * 1.859375
    end = threshold * 1.859375
    below, above = int(end) - 100, int(end) + 100
    # abs=0.006: whole cents, whatever happens to fractions of a cent
    assert calc_soli(below, config) == pytest.approx(
        0.119 * (below - threshold), abs=0.006
    )
    assert calc_soli(below, config) < 0.055 * below - 1
    assert calc_soli(above, config) == pytest.approx(0.055 * above, abs=0.006)
    assert calc_soli(above, config) < 0.119 * (above - threshold) - 1
    assert calc_soli(100000, config) == 5500.00


@pytest.mark.parametrize("year,threshold", SOLI_THRESHOLD.items())
def test_soli_threshold_doubles_under_joint_assessment(year, threshold):
    config = TaxConfig(year=year, is_married=True)
    assert calc_soli(2 * threshold, config) == 0
    assert calc_soli(2 * threshold + 100, config) == 11.90
    assert calc_soli(200000, config) == 11000.00


def test_soli_milderungszone_end_values():
    """Hand-computed ends of the Milderungszone (threshold * 1.859375)."""
    # 2024: 33,710.47 | 2025: 37,094.53 | 2026: 37,838.28
    assert calc_soli(33710, TaxConfig(year=2024)) == 1854.02  # 0.119 * 15580
    assert calc_soli(33712, TaxConfig(year=2024)) == 1854.16  # 0.055 * 33712
    assert calc_soli(37094, TaxConfig(year=2025)) == 2040.14  # 0.119 * 17144
    assert calc_soli(37096, TaxConfig(year=2025)) == 2040.28  # 0.055 * 37096
    assert calc_soli(37838, TaxConfig(year=2026)) == 2081.07  # 0.119 * 17488
    assert calc_soli(37840, TaxConfig(year=2026)) == 2081.20  # 0.055 * 37840
