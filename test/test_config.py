import pytest

from netto.config import TaxConfig
from netto.exceptions import InvalidConfiguration, UnsupportedTaxYear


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
