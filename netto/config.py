from dataclasses import dataclass

from netto.data_loader import SUPPORTED_YEARS
from netto.exceptions import InvalidConfiguration, UnsupportedTaxYear


def _check_rate(name: str, value: object) -> None:
    """Rates are fractions of the base (0.09 for 9 %), not percentages."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError(f"{name} must be a number, got {type(value)}")
    if not 0 <= value <= 1:  # also rejects NaN
        raise InvalidConfiguration(
            f"{name} must be a fraction between 0 and 1 "
            f"(e.g. 0.09 for 9 %), got {value}"
        )


@dataclass(slots=True)
class TaxConfig:
    """
    Configuration for tax and social security calculations.

    Parameters
    ----------
    year : int
        Tax year (2018-2032, default: 2025). Years 2018-2026 use enacted
        law, 2027-2032 are forecasts
        (see netto/data/README.md for assumptions).
    has_children : bool
        Has (or ever had) children - removes the childless surcharge on
        nursing insurance. Automatically set to True if num_children > 0.
    num_children : int
        Number of children entitled to Kindergeld / child allowances.
        When > 0, calc_netto includes Kindergeld in the result and applies
        the Günstigerprüfung (Kindergeld vs. Kinderfreibetrag).
    is_married : bool
        Joint assessment (Ehegattensplitting): splitting tariff and
        doubled soli exemption threshold
    extra_health_insurance : float or None
        Total health insurance Zusatzbeitrag (e.g. 0.029 for 2.9%; the
        employee pays half, in 2018 all of it). Defaults to None, which uses the official
        year-specific average rate from the data files. Set explicitly to
        match your Krankenkasse.
    church_tax : float
        Church tax rate as a fraction of the income tax (0.09 or 0.08
        depending on the state; set to 0.0 for none)

    Raises
    ------
    UnsupportedTaxYear
        If ``year`` is not covered by the bundled tax data
    InvalidConfiguration
        If a value is out of range (negative ``num_children``, a rate
        outside 0..1)
    TypeError
        If a value has the wrong type

    Examples
    --------
    >>> TaxConfig()
    >>> TaxConfig(year=2025, is_married=True, has_children=True)
    >>> TaxConfig(year=2026, is_married=True, num_children=2)
    >>> TaxConfig(church_tax=0.0)
    >>> TaxConfig(extra_health_insurance=0.019)  # cheap Krankenkasse
    """

    year: int = 2025
    has_children: bool = False
    num_children: int = 0
    is_married: bool = False
    extra_health_insurance: float | None = None
    church_tax: float = 0.09

    def __post_init__(self):
        """Validate configuration values."""
        if isinstance(self.year, bool) or not isinstance(self.year, int):
            raise TypeError(f"year must be int, got {type(self.year)}")
        if self.year not in SUPPORTED_YEARS:
            raise UnsupportedTaxYear(
                f"year must be between {SUPPORTED_YEARS[0]} and "
                f"{SUPPORTED_YEARS[-1]}, got {self.year}"
            )
        if not isinstance(self.has_children, bool):
            raise TypeError(f"has_children must be bool, got {type(self.has_children)}")
        if not isinstance(self.num_children, int) or isinstance(
            self.num_children, bool
        ):
            raise TypeError(f"num_children must be int, got {type(self.num_children)}")
        if self.num_children < 0:
            raise InvalidConfiguration(
                f"num_children must be non-negative, got {self.num_children}"
            )
        if self.num_children > 0:
            self.has_children = True
        if not isinstance(self.is_married, bool):
            raise TypeError(f"is_married must be bool, got {type(self.is_married)}")
        if self.extra_health_insurance is not None:
            _check_rate("extra_health_insurance", self.extra_health_insurance)
        _check_rate("church_tax", self.church_tax)
