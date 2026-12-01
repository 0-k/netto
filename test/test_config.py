import dataclasses
from fractions import Fraction

import numpy as np
import pytest

from netto.config import TaxConfig
from netto.exceptions import (
    InvalidConfiguration,
    InvalidInputType,
    NettoError,
    UnsupportedTaxYear,
)


def test_taxconfig_defaults():
    """Test that TaxConfig uses correct default values"""
    config = TaxConfig()
    assert config.year == 2025
    assert config.has_children is False
    assert config.is_married is False
    assert config.extra_health_insurance is None  # year-specific average
    assert config.church_tax == 0.09


def test_taxconfig_custom_values():
    """Test creating TaxConfig with custom values"""
    config = TaxConfig(
        year=2025,
        has_children=True,
        is_married=True,
        extra_health_insurance=0.02,
        church_tax=0.08,
    )
    assert config.year == 2025
    assert config.has_children is True
    assert config.is_married is True
    assert config.extra_health_insurance == 0.02
    assert config.church_tax == 0.08


def test_taxconfig_validation_year_range():
    """Test that year validation works"""
    with pytest.raises(ValueError):
        TaxConfig(year=2017)  # Too early
    with pytest.raises(ValueError):
        TaxConfig(year=2033)  # Too late


def test_taxconfig_validation_negative_rates():
    """Test that negative rates are rejected"""
    with pytest.raises(ValueError):
        TaxConfig(extra_health_insurance=-0.01)
    with pytest.raises(ValueError):
        TaxConfig(church_tax=-0.01)


def test_taxconfig_validation_type_errors():
    """Test that type validation works"""
    with pytest.raises(TypeError):
        TaxConfig(year="2022")  # String instead of int
    with pytest.raises(TypeError):
        TaxConfig(has_children="True")  # String instead of bool
    with pytest.raises(TypeError):
        TaxConfig(is_married=1)  # Int instead of bool


def test_taxconfig_unsupported_year_is_specific_exception():
    with pytest.raises(UnsupportedTaxYear, match="2018 and 2032"):
        TaxConfig(year=1999)
    with pytest.raises(TypeError):
        TaxConfig(year=True)


@pytest.mark.parametrize("field", ["church_tax", "extra_health_insurance"])
@pytest.mark.parametrize("value", [-0.01, 1.5, 9, float("nan")])
def test_taxconfig_rates_must_be_fractions(field, value):
    """9 instead of 0.09 is the classic mistake - reject it loudly."""
    with pytest.raises(InvalidConfiguration, match=field):
        TaxConfig(**{field: value})


@pytest.mark.parametrize("field", ["church_tax", "extra_health_insurance"])
def test_taxconfig_rates_must_be_numbers(field):
    with pytest.raises(TypeError, match=field):
        TaxConfig(**{field: "0.09"})


def test_taxconfig_negative_children_is_configuration_error():
    with pytest.raises(InvalidConfiguration):
        TaxConfig(num_children=-1)


@pytest.mark.parametrize("field", ["church_tax", "extra_health_insurance"])
@pytest.mark.parametrize(
    "value", [np.float64(0.08), np.float32(0.08), np.int64(0), Fraction(2, 25)]
)
def test_taxconfig_rates_accept_any_real_number(field, value):
    """NumPy scalars are not int/float subclasses but are numbers.Real."""
    config = TaxConfig(**{field: value})
    stored = getattr(config, field)
    assert type(stored) is float
    assert stored == float(value)


def test_taxconfig_accepts_numpy_integers():
    config = TaxConfig(year=np.int64(2024), num_children=np.int32(2))
    assert config == TaxConfig(year=2024, num_children=2)
    assert type(config.year) is int
    assert type(config.num_children) is int


@pytest.mark.parametrize(
    "kwargs",
    [
        {"church_tax": "0.09"},
        {"church_tax": True},
        {"church_tax": np.bool_(True)},
        {"extra_health_insurance": [0.02]},
        {"year": "2022"},
        {"year": 2022.0},
        {"num_children": 1.5},
        {"num_children": True},
        {"has_children": 1},
        {"is_married": "yes"},
        {"single_parent": 1},
    ],
)
def test_taxconfig_type_errors_belong_to_the_netto_hierarchy(kwargs):
    """Wrong types raise InvalidInputType: a NettoError AND a TypeError."""
    with pytest.raises(InvalidInputType) as excinfo:
        TaxConfig(**kwargs)
    assert isinstance(excinfo.value, NettoError)
    assert isinstance(excinfo.value, TypeError)
    assert not isinstance(excinfo.value, ValueError)


def test_value_exceptions_remain_value_errors():
    from netto.exceptions import InvalidSalary

    for cls in (UnsupportedTaxYear, InvalidSalary, InvalidConfiguration):
        assert issubclass(cls, NettoError)
        assert issubclass(cls, ValueError)
    assert issubclass(InvalidInputType, NettoError)
    assert issubclass(InvalidInputType, TypeError)


def test_taxconfig_is_frozen():
    """Mutation used to leave has_children stale and bypass validation."""
    config = TaxConfig(year=2025)
    with pytest.raises(dataclasses.FrozenInstanceError):
        config.num_children = 2
    with pytest.raises(dataclasses.FrozenInstanceError):
        config.year = 2050
    assert config == TaxConfig(year=2025)
    assert hash(config) == hash(TaxConfig(year=2025))


def test_taxconfig_replace_revalidates_and_rederives():
    config = TaxConfig(year=2025)
    with_children = dataclasses.replace(config, num_children=2)
    assert with_children.has_children is True
    assert config.has_children is False
    with pytest.raises(UnsupportedTaxYear):
        dataclasses.replace(config, year=2050)


def test_taxconfig_single_parent_defaults_to_false():
    assert TaxConfig().single_parent is False
    assert TaxConfig(num_children=2).single_parent is False


def test_taxconfig_single_parent_requires_unmarried_with_children():
    assert TaxConfig(num_children=1, single_parent=True).single_parent is True
    with pytest.raises(InvalidConfiguration, match="single_parent"):
        TaxConfig(single_parent=True)
    with pytest.raises(InvalidConfiguration, match="single_parent"):
        TaxConfig(single_parent=True, has_children=True)
    with pytest.raises(InvalidConfiguration, match="single_parent"):
        TaxConfig(single_parent=True, is_married=True, num_children=1)
    with pytest.raises(InvalidConfiguration, match="single_parent"):
        dataclasses.replace(
            TaxConfig(num_children=1, single_parent=True), is_married=True
        )
