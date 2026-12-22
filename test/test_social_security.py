import pytest

import netto.social_security as social_security
from netto.config import TaxConfig


@pytest.fixture
def default_config():
    """Fixture providing default config for tests"""
    return TaxConfig(
        year=2022, extra_health_insurance=0.014, church_tax=0.09, has_children=False
    )


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.093),
        (84600, 0.093),
        (84601, 0),
        (100000, 0),
    ],
)
def test_get_rate_pension(salary, expected, default_config):
    """Test pension rate calculation"""
    result = social_security.get_rate_pension(salary, default_config)
    assert result == expected


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.08),
        (58050, 0.08),
        (58051, 0),
        (100000, 0),
    ],
)
def test_get_rate_health(salary, expected, default_config):
    """Test health insurance rate calculation"""
    result = social_security.get_rate_health(salary, default_config)
    assert result == expected


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.093 * 10000),
        (84600, 0.093 * 84600),
        (84601, 0.093 * 84600),
        (100000, 0.093 * 84600),
    ],
)
def test_calc_insurance_pension(salary, expected, default_config):
    """Test pension insurance calculation"""
    result = social_security.calc_insurance_pension(salary, default_config)
    assert result == expected


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.08 * 10000),
        (58050, 0.08 * 58050),
        (58051, 0.08 * 58050),
        (100000, 0.08 * 58050),
    ],
)
def test_calc_insurance_health(salary, expected, default_config):
    """Test health insurance calculation"""
    result = social_security.calc_insurance_health(salary, default_config)
    assert result == expected


def test_calc_deductible_social_security(default_config):
    """Test deductible social security calculation"""
    assert social_security.calc_deductible_social_security(0, default_config) == 0
    # Pension 30000 * 9.3 % * 88 % = 2455.20; health 30000 * 8.0 % = 2400,
    # less 4 % Krankengeld share (§ 10 Abs. 1 Nr. 3 S. 4 EStG) = 2304;
    # nursing 30000 * 1.875 % = 562.50; each rounded up to full euros.
    assert (
        social_security.calc_deductible_social_security(30000, default_config)
        == 2456 + 2304 + 563
    )


@pytest.mark.parametrize(
    "salary", [0, 10000, 20000, 30000, 40000, 50000, 60000, 70000, 80000, 90000, 100000]
)
def test_sameness_of_calc_social_security(salary, default_config):
    """Test that both social security calculation methods give same results"""
    result_direct = social_security.calc_social_security(salary, default_config)
    result_integration = social_security.calc_social_security_by_integration(
        salary, default_config
    )
    assert result_direct == result_integration


@pytest.mark.parametrize(
    "salary", [0, 10000, 20000, 30000, 40000, 50000, 60000, 70000, 80000, 90000, 100000]
)
def test_sameness_of_calc_social_security_different_config(salary):
    """Test social security calculation with different config"""
    config = TaxConfig(extra_health_insurance=0.015, has_children=True)
    result_direct = social_security.calc_social_security(salary, config)
    result_integration = social_security.calc_social_security_by_integration(
        salary, config
    )
    assert abs(result_direct - result_integration) < 0.02


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.0805),
        (58050, 0.0805),
        (58051, 0),
        (100000, 0),
    ],
)
def test_get_rate_health_different_config(salary, expected):
    """Test health rate with different extra health insurance"""
    config = TaxConfig(year=2022, extra_health_insurance=0.015)
    result = social_security.get_rate_health(salary, config)
    assert abs(result - expected) < 0.0001


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.01875),
        (58050, 0.01875),
        (58051, 0),
        (100000, 0),
    ],
)
def test_get_rate_nursing_no_children(salary, expected):
    """Test nursing rate without children (includes extra rate)"""
    config = TaxConfig(year=2022, has_children=False)
    result = social_security.get_rate_nursing(salary, config)
    assert result == expected


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (10000, 0.01525),
        (58050, 0.01525),
        (58051, 0),
        (100000, 0),
    ],
)
def test_get_rate_nursing_with_children(salary, expected):
    """Test nursing rate with children (no extra rate)"""
    config = TaxConfig(year=2022, has_children=True)
    result = social_security.get_rate_nursing(salary, config)
    assert result == expected


@pytest.mark.parametrize(
    "year,surcharge",
    [
        (2026, 0.006),
        (2027, 0.009),  # Pflegeneuordnungsgesetz: 0.6 -> 0.9 from 2027-01-01
        (2032, 0.009),  # forecast carries the 2027 value forward
    ],
)
def test_nursing_childless_surcharge_by_year(year, surcharge):
    """The Kinderlosenzuschlag is paid by the employee alone, on top of the
    half general rate"""
    childless = social_security.get_rate_nursing(10000, TaxConfig(year=year))
    parent = social_security.get_rate_nursing(
        10000, TaxConfig(year=year, has_children=True)
    )
    assert childless - parent == pytest.approx(surcharge)


@pytest.mark.parametrize(
    "year,average_zusatzbeitrag",
    [
        (2018, 0.010),
        (2022, 0.013),
        (2024, 0.017),
        (2025, 0.025),
        (2026, 0.029),
        (2027, 0.029),  # official average
        (2032, 0.034),  # forecast
    ],
)
def test_get_rate_health_uses_year_average(year, average_zusatzbeitrag):
    """With extra_health_insurance=None, the official year-specific average
    Zusatzbeitrag from the data files applies (employee pays half, in 2018
    all of it)"""
    config = TaxConfig(year=year)
    result = social_security.get_rate_health(10000, config)
    employee_share = 1 if year == 2018 else 0.5
    assert result == pytest.approx(0.073 + average_zusatzbeitrag * employee_share)


def test_get_rate_health_config_overrides_year_average():
    """An explicit extra_health_insurance overrides the year average"""
    config = TaxConfig(year=2026, extra_health_insurance=0.019)
    result = social_security.get_rate_health(10000, config)
    assert result == pytest.approx(0.073 + 0.019 / 2)


def test_get_rate_health_zero_override_is_honored():
    """extra_health_insurance=0.0 means no Zusatzbeitrag, not 'use average'"""
    config = TaxConfig(year=2026, extra_health_insurance=0.0)
    result = social_security.get_rate_health(10000, config)
    assert result == pytest.approx(0.073)


def test_get_rate_pension_with_default_none_config():
    """Test that get_rate_pension works when config=None"""
    result = social_security.get_rate_pension(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_get_rate_unemployment_with_default_none_config():
    """Test that get_rate_unemployment works when config=None"""
    result = social_security.get_rate_unemployment(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_get_rate_health_with_default_none_config():
    """Test that get_rate_health works when config=None"""
    result = social_security.get_rate_health(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_get_rate_nursing_with_default_none_config():
    """Test that get_rate_nursing works when config=None"""
    result = social_security.get_rate_nursing(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_calc_insurance_pension_with_default_none_config():
    """Test that calc_insurance_pension works when config=None"""
    result = social_security.calc_insurance_pension(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_calc_insurance_health_with_default_none_config():
    """Test that calc_insurance_health works when config=None"""
    result = social_security.calc_insurance_health(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_calc_social_security_with_default_none_config():
    """Test that calc_social_security works when config=None"""
    result = social_security.calc_social_security(50000)
    assert isinstance(result, float)
    assert result >= 0


def test_calc_deductible_social_security_with_default_none_config():
    """Test that calc_deductible_social_security works when config=None"""
    result = social_security.calc_deductible_social_security(50000)
    assert isinstance(result, int | float)
    assert result >= 0


def test_health_zusatzbeitrag_paid_by_employee_alone_in_2018():
    """Parity financing of the Zusatzbeitrag only returned on 2019-01-01"""
    assert social_security.calc_insurance_health(
        50000, TaxConfig(year=2018)
    ) == pytest.approx(50000 * 0.083)
    assert social_security.calc_insurance_health(
        50000, TaxConfig(year=2019, extra_health_insurance=0.01)
    ) == pytest.approx(50000 * 0.078)


def test_nursing_2023_uses_year_average_rate():
    """1.525% / 0.35% until June, 1.7% / 0.6% from July 2023"""
    childless = social_security.calc_insurance_nursing(50000, TaxConfig(year=2023))
    with_child = social_security.calc_insurance_nursing(
        50000, TaxConfig(year=2023, has_children=True)
    )
    assert with_child == pytest.approx(50000 * (0.01525 + 0.017) / 2)
    assert childless - with_child == pytest.approx(50000 * (0.0035 + 0.006) / 2)


@pytest.mark.parametrize("year", [2018, 2022, 2025, 2032])
def test_social_security_by_integration_around_ceilings(year):
    """Salaries just around and far above the contribution ceilings"""
    config = TaxConfig(year=year)
    limits = social_security.social_security_curve[year]
    salaries = [199900, 50_000_000]
    for type in ("pension", "health"):
        limit = limits[type]["limit"]
        salaries += [limit - 1, limit, limit + 1, limit + 3333]
    for salary in salaries:
        assert social_security.calc_social_security_by_integration(
            salary, config
        ) == pytest.approx(
            social_security.calc_social_security(salary, config), abs=0.01
        )


def test_contributions_are_zero_for_negative_salary():
    config = TaxConfig(year=2025)
    assert social_security.calc_insurance_pension(-100, config) == 0
    assert social_security.calc_social_security(-100, config) == 0


@pytest.mark.parametrize("year", [2018, 2019, 2022, 2025, 2026])
@pytest.mark.parametrize("salary", [30000, 55000, 200000])
def test_deductible_health_contribution_is_reduced_by_four_percent(year, salary):
    """§ 10 Abs. 1 Nr. 3 S. 4 EStG: 4 % of the contribution (incl. the
    Zusatzbeitrag) finance the Krankengeld and are not deductible."""
    config = TaxConfig(year=year)
    assert social_security.calc_insurance_health_deductable(
        salary, config
    ) == pytest.approx(
        social_security.calc_insurance_health(salary, config) * 0.96, abs=0.005
    )


def test_deductible_health_contribution_hand_computed():
    # 2025: 7.3 % + 2.5 % / 2 = 8.55 % of 50,000 = 4,275; less 4 % = 4,104
    assert social_security.calc_insurance_health_deductable(
        50000, TaxConfig(year=2025)
    ) == pytest.approx(4104)
    # above the ceiling of 66,150: 5,655.83 * 0.96 = 5,429.59
    assert social_security.calc_insurance_health_deductable(
        100000, TaxConfig(year=2025)
    ) == pytest.approx(66150 * 0.0855 * 0.96, abs=0.005)
    # not the former flat 0.3 percentage points (8.25 % of 50,000 = 4,125)
    assert social_security.calc_insurance_health_deductable(
        50000, TaxConfig(year=2025)
    ) != pytest.approx(4125)


def test_deductible_health_contribution_follows_the_zusatzbeitrag():
    """The 4 % also apply to the Zusatzbeitrag of an expensive Krankenkasse."""
    config = TaxConfig(year=2025, extra_health_insurance=0.04)
    assert social_security.calc_insurance_health_deductable(
        40000, config
    ) == pytest.approx(40000 * (0.073 + 0.02) * 0.96)


def test_deductible_health_contribution_is_not_ceiled_up_by_float_noise():
    """An exact euro amount must not become one euro more in the deduction."""
    config = TaxConfig(year=2025)
    # 50,000 * 8.55 % * 0.96 = 4,104 exactly
    assert social_security.calc_deductible_social_security(50000, config) == (
        4650 + 4104 + 1200
    )
