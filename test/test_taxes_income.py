import pytest

import netto.taxes_income as taxes_income
from netto.config import TaxConfig


@pytest.fixture
def default_config():
    """Fixture providing default config for tests"""
    return TaxConfig(
        year=2022, extra_health_insurance=0.014, church_tax=0.09, has_children=False
    )


@pytest.mark.parametrize(
    "taxable_income,expected_rate",
    [
        (-1000, 0),
        (0, 0),
        (10346, 0),
        (10347, 0.14),
        (14926, 0.2397),
        (58596, 0.42),
        (58597, 0.42),
        (100000, 0.42),
        (277826, 0.45),
        (277827, 0.45),
    ],
)
def test_get_marginal_tax_rate(taxable_income, expected_rate, default_config):
    """Test marginal tax rate calculation for various income levels"""
    result = taxes_income.get_marginal_tax_rate(taxable_income, default_config)
    assert result == expected_rate


@pytest.mark.parametrize(
    "taxable_income,expected_rate",
    [
        (10346, 0),
        (10347, 0),
        (10346 * 2, 0),
        (10347 * 2, 0.14),
    ],
)
def test_get_marginal_tax_rate_married(taxable_income, expected_rate):
    """Test marginal tax rate for married couples (doubled brackets)"""
    config = TaxConfig(year=2022, is_married=True)
    result = taxes_income.get_marginal_tax_rate(taxable_income, config)
    assert result == expected_rate


@pytest.mark.parametrize(
    "taxable_income",
    [
        12000,
        0,
        10000,
        20000,
        30000,
        40000,
        50000,
        60000,
        70000,
        80000,
        90000,
        100000,
        300000,
    ],
)
def test_sameness_of_calc_income_tax_methods(taxable_income, default_config):
    """Both methods agree; the formula result is floored to full euros"""
    result_direct = taxes_income.calc_income_tax(taxable_income, default_config)
    result_integration = taxes_income.calc_income_tax_by_integration(
        taxable_income, default_config
    )
    assert -0.1 < result_integration - result_direct < 1.1


@pytest.mark.parametrize(
    "taxable_income", [10000, 30000, 60000, 100000, 200000, 600000]
)
def test_calc_income_tax_married_equals_splitting(taxable_income, default_config):
    """Married income tax must equal the official splitting tariff: 2 * T(zvE/2)"""
    married_config = TaxConfig(year=2022, is_married=True)
    result = taxes_income.calc_income_tax(taxable_income, married_config)
    expected = 2 * taxes_income.calc_income_tax(taxable_income / 2, default_config)
    assert result == pytest.approx(expected)


@pytest.mark.parametrize("year", list(range(2018, 2033)))
def test_income_tax_methods_agree_all_years(year):
    """The exact formula and the integration method must agree for every
    supported year - this cross-checks the polynomial coefficients against
    the bracket boundaries in the data files"""
    config = TaxConfig(year=year, church_tax=0.0)
    for taxable_income in [15000, 40000, 80000, 300000]:
        direct = taxes_income.calc_income_tax(taxable_income, config)
        integrated = taxes_income.calc_income_tax_by_integration(taxable_income, config)
        assert abs(direct - integrated) < 2, (
            f"year {year}, taxable income {taxable_income}: "
            f"formula {direct} vs integration {integrated}"
        )


@pytest.mark.parametrize("taxable_income", [0, 20000, 50000, 100000, 300000])
def test_sameness_of_calc_income_tax_methods_married(taxable_income):
    """Both income tax calculation methods must agree for married couples"""
    married_config = TaxConfig(year=2022, is_married=True)
    result_direct = taxes_income.calc_income_tax(taxable_income, married_config)
    result_integration = taxes_income.calc_income_tax_by_integration(
        taxable_income, married_config
    )
    # splitting doubles the floored tax on half the income: up to 2 EUR lower
    assert -0.1 < result_integration - result_direct < 2.1


@pytest.mark.parametrize(
    "year,expected",
    [
        (2018, 48964),  # 50000 - 1000 (Werbungskosten) - 36 (Sonderausgaben)
        (2021, 48964),
        (2022, 48764),  # Werbungskosten-Pauschbetrag raised to 1200
        (2023, 48734),  # Werbungskosten-Pauschbetrag raised to 1230
        (2025, 48734),
    ],
)
def test_calc_taxable_income_year_aware_lump_sums(year, expected):
    """Test that lump-sum deductions match the year-specific Pauschbeträge"""
    config = TaxConfig(year=year)
    result = taxes_income.calc_taxable_income(50000, 0, config=config)
    assert result == expected


def test_calc_taxable_income_married_doubles_sonderausgaben():
    """Married couples get the doubled Sonderausgaben-Pauschbetrag (72 instead of 36)"""
    config = TaxConfig(year=2025, is_married=True)
    result = taxes_income.calc_taxable_income(50000, 0, config=config)
    assert result == 48698  # 50000 - 1230 - 72


def test_calc_taxable_income_dual_earner():
    """Each earner gets their own Werbungskosten-Pauschbetrag"""
    config = TaxConfig(year=2025, is_married=True)
    result = taxes_income.calc_taxable_income(
        50000, 0, config=config, partner_salary=40000
    )
    assert result == 87468  # (50000 - 1230) + (40000 - 1230) - 72


def test_calc_taxable_income_partner_below_pauschbetrag():
    """The partner's Werbungskosten deduction cannot exceed their income"""
    config = TaxConfig(year=2025, is_married=True)
    result = taxes_income.calc_taxable_income(
        50000, 0, config=config, partner_salary=500
    )
    assert result == 48698  # partner income fully offset by the lump sum


def test_get_marginal_tax_rate_with_default_none_config():
    """Test that get_marginal_tax_rate works when config=None"""
    result = taxes_income.get_marginal_tax_rate(50000)
    assert isinstance(result, float)
    assert 0 <= result <= 1


def test_calc_income_tax_with_default_none_config():
    """Test that calc_income_tax works when config=None"""
    result = taxes_income.calc_income_tax(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_calc_income_tax_by_integration_with_default_none_config():
    """Test that calc_income_tax_by_integration works when config=None"""
    result = taxes_income.calc_income_tax_by_integration(50000)
    assert isinstance(result, float)
    assert result >= 0


@pytest.mark.parametrize("year", list(range(2018, 2033)))
@pytest.mark.parametrize("is_married", [False, True])
def test_integration_matches_formula_at_bracket_boundaries(year, is_married):
    """Around the Grundfreibetrag and the top-rate step the marginal rate
    jumps; the integration must still agree with the official formula"""
    config = TaxConfig(year=year, is_married=is_married)
    factor = 2 if is_married else 1
    curve = taxes_income.TAX_CURVE_DATA[year]
    for bracket in range(4):
        boundary = curve[bracket]["step"] * factor
        for taxable_income in (boundary - 50, boundary, boundary + 50, boundary * 2):
            direct = taxes_income.calc_income_tax(taxable_income, config)
            integrated = taxes_income.calc_income_tax_by_integration(
                taxable_income, config
            )
            # floored to full euros (twice under splitting)
            assert -0.1 < integrated - direct < factor + 0.1


def test_integration_exact_for_very_high_income():
    config = TaxConfig(year=2025)
    at_step = taxes_income.calc_income_tax_by_integration(277826, config)
    result = taxes_income.calc_income_tax_by_integration(200_000_000, config)
    assert result == pytest.approx(at_step + 0.45 * (200_000_000 - 277826))


def test_calc_income_tax_with_progression_is_exported():
    import netto

    assert (
        netto.calc_income_tax_with_progression
        is taxes_income.calc_income_tax_with_progression
    )
    assert "calc_income_tax_with_progression" in netto.__all__


def test_calc_income_tax_returns_full_euros():
    """§ 32a EStG floors the tax to full euros (it used to be unrounded)."""
    for year in (2018, 2022, 2026, 2032):
        for is_married in (False, True):
            config = TaxConfig(year=year, is_married=is_married)
            for taxable_income in (15000, 33333, 71234.56, 123456, 400000):
                tax = taxes_income.calc_income_tax(taxable_income, config)
                assert tax == int(tax)
                assert isinstance(tax, float)
                # never above the unrounded integral of the marginal rates
                assert (
                    tax
                    <= taxes_income.calc_income_tax_by_integration(
                        taxable_income, config
                    )
                    + 0.05
                )


def test_calc_income_tax_floors_instead_of_rounding():
    # 2022, 30,000 EUR: z = 1.5074, (206.43 z + 2397) z + 869.32 = 4,951.63;
    # round() would give 4,952
    assert taxes_income.calc_income_tax(30000, TaxConfig(year=2022)) == 4951
    # the taxable income is floored as well: 30,000.99 is taxed like 30,000
    assert taxes_income.calc_income_tax(30000.99, TaxConfig(year=2022)) == 4951


def test_calc_income_tax_zero_is_float():
    assert taxes_income.calc_income_tax(0, TaxConfig(year=2025)) == 0
    assert isinstance(taxes_income.calc_income_tax(0, TaxConfig(year=2025)), float)


@pytest.mark.parametrize(
    "year,base",
    [(2018, 1908), (2019, 1908), (2020, 4008), (2021, 4008)]
    + [(2022, 4008), (2023, 4260), (2024, 4260), (2025, 4260), (2026, 4260)],
)
def test_single_parent_relief_amounts(year, base):
    """§ 24b EStG: base amount plus 240 EUR per further child."""
    for num_children in (1, 2, 4):
        config = TaxConfig(year=year, num_children=num_children, single_parent=True)
        assert taxes_income.calc_single_parent_relief(config) == base + 240 * (
            num_children - 1
        )


def test_single_parent_relief_is_zero_without_the_flag():
    assert taxes_income.calc_single_parent_relief() == 0
    assert taxes_income.calc_single_parent_relief(TaxConfig(num_children=3)) == 0
    assert (
        taxes_income.calc_single_parent_relief(
            TaxConfig(is_married=True, num_children=3)
        )
        == 0
    )


def test_single_parent_relief_reduces_taxable_income():
    plain = TaxConfig(year=2025, num_children=2)
    relieved = TaxConfig(year=2025, num_children=2, single_parent=True)
    assert taxes_income.calc_taxable_income(
        50000, 9000, config=plain
    ) - taxes_income.calc_taxable_income(50000, 9000, config=relieved) == (4260 + 240)
    # never below zero
    assert taxes_income.calc_taxable_income(3000, 0, config=relieved) == 0


def test_single_parent_relief_is_exported():
    import netto

    assert netto.calc_single_parent_relief is taxes_income.calc_single_parent_relief
    assert "calc_single_parent_relief" in netto.__all__
