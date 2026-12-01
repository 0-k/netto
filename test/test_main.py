from io import StringIO
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

import netto.main as main
from netto.config import TaxConfig
from netto.exceptions import (
    InvalidConfiguration,
    InvalidInputType,
    InvalidSalary,
    NettoError,
    UnsupportedTaxYear,
)


@pytest.fixture
def default_config():
    """Fixture providing default config for tests"""
    return TaxConfig(
        year=2022, extra_health_insurance=0.014, church_tax=0.09, has_children=False
    )


@pytest.fixture
def alternate_config():
    """Fixture providing alternate config for tests"""
    return TaxConfig(
        year=2022, extra_health_insurance=0.015, church_tax=0.0, has_children=True
    )


@pytest.mark.parametrize(
    "salary,expected",
    [
        (0, 0),
        (30000, 20552.06),
        (60000, 35791.96),
        (90000, 49950.54),
        (120000, 64958.97),
    ],
)
def test_calc_netto_with_default_config(salary, expected, default_config):
    """Test calc_netto with various salaries using default config"""
    result = main.calc_netto(salary, config=default_config)
    assert abs(result - expected) < 1


@pytest.mark.parametrize(
    "salary,expected",
    [
        (30000, 20892.7),
        (60000, 36905.31),
        (90000, 52086.0),
        (120000, 68233.14),
    ],
)
def test_calc_netto_with_alternate_config(salary, expected, alternate_config):
    """Test calc_netto with alternate config (no church tax, with children)"""
    result = main.calc_netto(salary, config=alternate_config)
    assert abs(result - expected) < 1


@pytest.mark.parametrize(
    "desired_netto,expected_gross",
    [
        (20892.7, 30000),
        (36905.31, 60000),
        (52086.0, 90000),
        (68233.14, 120000),
    ],
)
def test_calc_inverse_netto(desired_netto, expected_gross, alternate_config):
    """Test inverse netto calculation"""
    result = main.calc_inverse_netto(desired_netto, config=alternate_config)
    assert abs(result - expected_gross) <= 1


def test_calc_inverse_netto_roundtrip(alternate_config):
    """Test that calc_inverse_netto and calc_netto are inverses"""
    salary = 10000
    netto = main.calc_netto(salary, config=alternate_config)
    gross = main.calc_inverse_netto(netto, config=alternate_config)
    assert gross == salary


@pytest.fixture
def married_config():
    """Fixture providing a married config for tests"""
    return TaxConfig(year=2025, is_married=True, church_tax=0.0)


@pytest.mark.parametrize(
    "salary,expected",
    [
        (50000, 36256.84),
        (100000, 67007.88),
        (150000, 98592.43),  # income tax 33940 is below married soli threshold 39900
        (250000, 152433.52),
    ],
)
def test_calc_netto_married(salary, expected, married_config):
    """Test married netto (splitting tariff, doubled soli threshold)"""
    result = main.calc_netto(salary, config=married_config)
    assert abs(result - expected) < 1


def test_calc_netto_married_higher_than_single(married_config):
    """Splitting must never yield less netto than the single tariff"""
    single_config = TaxConfig(year=2025, church_tax=0.0)
    for salary in [30000, 60000, 100000, 150000, 250000]:
        assert main.calc_netto(salary, config=married_config) >= main.calc_netto(
            salary, config=single_config
        )


def test_calc_netto_dual_income(married_config):
    """Test household netto for a dual-income married couple"""
    result = main.calc_netto(80000, config=married_config, partner_salary=80000)
    assert abs(result - 96322.7) < 1


def test_calc_netto_dual_income_pays_more_social_security(married_config):
    """Same household income, but two earners below the contribution ceilings
    pay more social security than a single earner above them"""
    single_earner = main.calc_netto(160000, config=married_config)
    dual_earner = main.calc_netto(80000, config=married_config, partner_salary=80000)
    assert dual_earner < single_earner


def test_calc_netto_partner_salary_zero_equals_single_earner(married_config):
    """partner_salary=0 must behave exactly like the single-earner call"""
    assert main.calc_netto(
        100000, config=married_config, partner_salary=0
    ) == main.calc_netto(100000, config=married_config)


def test_calc_netto_partner_salary_requires_married(default_config):
    """partner_salary without is_married must raise"""
    with pytest.raises(ValueError, match="is_married"):
        main.calc_netto(50000, config=default_config, partner_salary=10000)


def test_calc_netto_negative_partner_salary(married_config):
    """Negative partner_salary must raise"""
    with pytest.raises(ValueError, match="non-negative"):
        main.calc_netto(50000, config=married_config, partner_salary=-1)


def test_calc_inverse_netto_dual_income_roundtrip(married_config):
    """Inverse calculation with a fixed partner salary recovers the gross salary"""
    netto = main.calc_netto(80000, config=married_config, partner_salary=50000)
    gross = main.calc_inverse_netto(netto, config=married_config, partner_salary=50000)
    assert abs(gross - 80000) <= 1


def test_calc_inverse_netto_partner_already_covers_desired(married_config):
    """A desired netto already reached by the partner salary alone must raise"""
    with pytest.raises(ValueError, match="partner salary alone"):
        main.calc_inverse_netto(20000, config=married_config, partner_salary=100000)


@pytest.mark.parametrize("year", list(range(2018, 2033)))
def test_calc_netto_all_years_smoke(year):
    """calc_netto must produce a plausible result for every supported year,
    including the 2027-2032 forecast years"""
    config = TaxConfig(year=year, church_tax=0.0)
    netto = main.calc_netto(60000, config=config)
    assert 30000 < netto < 60000


@patch("sys.stdout", new_callable=StringIO)
def test_verbose_print(mock_stdout, default_config):
    """Test that verbose mode prints expected output"""
    main.calc_netto(0, verbose=True, config=default_config)
    actual_output = mock_stdout.getvalue().strip()
    expected_output = (
        "Yearly Evaluation:\n"
        + f"Income Tax:      {0.0:>12}\n"
        + f"Soli:            {0.0:>12}\n"
        + f"Church Tax:      {0.0:>12}\n"
        + f"Social Security: {0.0:>12}"
    )
    assert actual_output == expected_output


def test_calc_netto_with_default_none_config():
    """Test that calc_netto works when config=None (uses default TaxConfig)"""
    result = main.calc_netto(30000)
    # Should use default TaxConfig (year=2022, etc.)
    assert isinstance(result, float)
    assert result > 0


def test_calc_inverse_netto_with_default_none_config():
    """Test that calc_inverse_netto works when config=None (uses default TaxConfig)"""
    result = main.calc_inverse_netto(30000)
    assert isinstance(result, float)
    assert abs(main.calc_netto(result) - 30000) < 1


@pytest.mark.parametrize(
    "config",
    [
        TaxConfig(),
        TaxConfig(year=2022),
        TaxConfig(year=2025, is_married=True, church_tax=0.0),
        TaxConfig(year=2026, is_married=True, num_children=3),
        TaxConfig(year=2030, num_children=1),
    ],
)
def test_calc_inverse_netto_converges_for_all_targets(config):
    """The solver must find a gross salary for every reachable target; the
    net income is a step function, so a secant method does not converge"""
    start = int(main.calc_netto(0, config=config)) + 1
    for desired_netto in range(start, 300000, 1499):
        gross = main.calc_inverse_netto(desired_netto, config=config)
        assert abs(main.calc_netto(gross, config=config) - desired_netto) < 1


def test_calc_inverse_netto_dual_income_low_primary_salary(married_config):
    """Targets just above the partner's net income need a small primary salary"""
    partner_only = main.calc_netto(0, config=married_config, partner_salary=50000)
    for desired_netto in (partner_only + 50, 40000, 45000, 50001):
        gross = main.calc_inverse_netto(
            desired_netto, config=married_config, partner_salary=50000
        )
        netto = main.calc_netto(gross, config=married_config, partner_salary=50000)
        assert 0 <= gross < desired_netto
        assert abs(netto - desired_netto) < 1


def test_calc_inverse_netto_zero_target():
    assert main.calc_inverse_netto(0) == 0
    assert main.calc_inverse_netto(1) == 1


def test_calc_inverse_netto_kindergeld_already_covers_desired():
    """A target below the Kindergeld must raise instead of returning a
    negative gross salary"""
    config = TaxConfig(year=2026, is_married=True, num_children=2)
    with pytest.raises(ValueError, match="Kindergeld"):
        main.calc_inverse_netto(1000, config=config)
    with pytest.raises(ValueError):
        main.calc_inverse_netto(-1)


def test_calc_inverse_netto_with_progression_income():
    gross = main.calc_inverse_netto(40000, progression_income=15000)
    assert gross > main.calc_inverse_netto(40000)
    assert abs(main.calc_netto(gross, progression_income=15000) - 40000) < 1


def test_calc_netto_rejects_negative_inputs():
    with pytest.raises(ValueError, match="salary"):
        main.calc_netto(-1000)
    with pytest.raises(ValueError, match="deductibles"):
        main.calc_netto(50000, deductibles=-10000)


@pytest.mark.parametrize(
    "config",
    [TaxConfig(year=2025), TaxConfig(year=2025, is_married=True, church_tax=0.0)],
)
def test_calc_netto_never_drops_with_a_raise(config):
    """A 1 EUR raise must not lower the net income (regression: numerical
    quadrature skipped slivers next to the bracket boundaries)"""
    previous = main.calc_netto(0, config=config)
    for salary in range(250, 650000, 250):
        current = main.calc_netto(salary, config=config)
        assert current >= previous
        previous = current
    assert main.calc_netto(89544, config=config) >= main.calc_netto(
        89543, config=config
    )


def test_package_exposes_version_and_bundled_data():
    import netto
    from netto import data_loader

    assert netto.__version__
    assert "__version__" in netto.__all__
    # data must live inside the package so that it ships in the wheel
    assert data_loader.DATA_DIR.parent == Path(netto.__file__).parent


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1])
@pytest.mark.parametrize(
    "argument", ["salary", "deductibles", "partner_salary", "progression_income"]
)
def test_calc_netto_rejects_invalid_amounts(argument, value, married_config):
    kwargs = {"salary": 50000, argument: value}
    with pytest.raises(InvalidSalary, match=argument):
        main.calc_netto(config=married_config, **kwargs)


@pytest.mark.parametrize("value", ["50000", None, True])
def test_calc_netto_rejects_non_numeric_salary(value):
    with pytest.raises(TypeError, match="salary must be a number"):
        main.calc_netto(value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -5])
def test_calc_inverse_netto_rejects_invalid_target(value):
    with pytest.raises(InvalidSalary, match="desired_netto"):
        main.calc_inverse_netto(value)


def test_partner_salary_without_marriage_is_a_configuration_error(default_config):
    with pytest.raises(InvalidConfiguration, match="is_married"):
        main.calc_netto(50000, config=default_config, partner_salary=1)


def test_exceptions_share_a_base_and_stay_value_errors():
    for exception in (InvalidSalary, InvalidConfiguration, UnsupportedTaxYear):
        assert issubclass(exception, NettoError)
        assert issubclass(exception, ValueError)


@pytest.mark.parametrize(
    "salary",
    [np.int64(50000), np.int32(50000), np.float64(50000), np.float32(5e4)],
)
def test_calc_netto_accepts_numpy_scalars(salary, default_config):
    """NumPy scalars are numbers.Real but mostly not int/float subclasses."""
    result = main.calc_netto(salary, config=default_config)
    assert result == main.calc_netto(50000, config=default_config)
    assert type(result) is float


def test_calc_netto_accepts_numpy_scalars_for_every_amount(married_config):
    expected = main.calc_netto(
        80000,
        deductibles=1000,
        config=married_config,
        partner_salary=40000,
        progression_income=5000,
    )
    assert (
        main.calc_netto(
            np.float32(80000),
            deductibles=np.int64(1000),
            config=married_config,
            partner_salary=np.float64(40000),
            progression_income=np.int16(5000),
        )
        == expected
    )


def test_calc_netto_over_a_numpy_array(default_config):
    salaries = np.linspace(20000, 100000, 5)
    assert [main.calc_netto(s, config=default_config) for s in salaries] == [
        main.calc_netto(float(s), config=default_config) for s in salaries
    ]


def test_calc_inverse_netto_accepts_numpy_scalars(default_config):
    assert main.calc_inverse_netto(
        np.float64(30000), config=default_config
    ) == main.calc_inverse_netto(30000, config=default_config)
    assert main.calc_inverse_netto(
        np.int64(30000), config=default_config
    ) == main.calc_inverse_netto(30000, config=default_config)


@pytest.mark.parametrize("value", ["50000", None, True, np.bool_(True), [50000], 5j])
def test_non_numeric_amounts_raise_a_netto_type_error(value):
    with pytest.raises(InvalidInputType, match="salary must be a number") as excinfo:
        main.calc_netto(value)
    assert isinstance(excinfo.value, TypeError)
    assert isinstance(excinfo.value, NettoError)
    with pytest.raises(InvalidInputType, match="desired_netto"):
        main.calc_inverse_netto(value)


def test_numpy_non_finite_and_negative_amounts_are_invalid_salaries():
    for value in (np.float64("nan"), np.float32("inf"), np.int64(-1)):
        with pytest.raises(InvalidSalary):
            main.calc_netto(value)


def test_check_amount_has_no_allow_negative_escape_hatch():
    import inspect

    assert list(inspect.signature(main._check_amount).parameters) == ["name", "value"]


def test_invalid_input_type_is_exported():
    import netto

    assert netto.InvalidInputType is InvalidInputType
    assert "InvalidInputType" in netto.__all__


def test_single_parent_relief_lowers_the_tax():
    """§ 24b EStG: 4,260 EUR less taxable income for a single parent."""
    base = TaxConfig(year=2025, num_children=1, church_tax=0.0)
    relieved = TaxConfig(year=2025, num_children=1, church_tax=0.0, single_parent=True)
    gain = main.calc_netto(60000, config=relieved) - main.calc_netto(60000, config=base)
    # between the entry rate and the top rate on 4,260 EUR
    assert 0.14 * 4260 < gain < 0.42 * 4260
    # same social security, same Kindergeld: only the tax differs
    assert main.calc_netto(5000, config=relieved) == main.calc_netto(5000, config=base)


def test_single_parent_is_opt_in():
    """Unmarried parents do not get the relief automatically."""
    assert main.calc_netto(
        60000, config=TaxConfig(year=2025, num_children=1)
    ) == main.calc_netto(
        60000, config=TaxConfig(year=2025, num_children=1, single_parent=False)
    )


def test_single_parent_relief_equals_a_deduction_of_the_same_amount():
    base = TaxConfig(year=2026, num_children=2)
    relieved = TaxConfig(year=2026, num_children=2, single_parent=True)
    assert main.calc_netto(70000, config=relieved) == main.calc_netto(
        70000, deductibles=4260 + 240, config=base
    )


def test_calc_inverse_netto_roundtrip_single_parent():
    config = TaxConfig(year=2025, num_children=1, single_parent=True)
    gross = main.calc_inverse_netto(40000, config=config)
    assert main.calc_netto(gross, config=config) == pytest.approx(40000, abs=1)


def test_integer_beyond_float_range_is_an_invalid_salary():
    with pytest.raises(InvalidSalary, match="salary must be finite"):
        main.calc_netto(10**400)
    with pytest.raises(InvalidSalary, match="non-negative|finite"):
        main.calc_netto(-(10**400))
