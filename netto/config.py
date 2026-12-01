import math
import numbers
from dataclasses import dataclass

from netto.data_loader import SUPPORTED_YEARS
from netto.exceptions import (
    InvalidConfiguration,
    InvalidInputType,
    UnsupportedTaxYear,
)


def _check_real(name: str, value: object) -> float:
    """Return ``value`` as a float; reject everything that is not a real number.

    Accepts any ``numbers.Real`` (int, float, NumPy scalars, Fraction) except
    bool, which is an int subclass but never a sensible amount or rate.
    """
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise InvalidInputType(f"{name} must be a number, got {type(value)}")
    try:
        return float(value)
    except OverflowError:  # an int beyond the float range
        return math.inf if value > 0 else -math.inf


def _check_int(name: str, value: object) -> int:
    """Return ``value`` as an int; accepts any ``numbers.Integral`` but bool."""
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise InvalidInputType(f"{name} must be int, got {type(value)}")
    return int(value)


def _check_bool(name: str, value: object) -> None:
    if not isinstance(value, bool):
        raise InvalidInputType(f"{name} must be bool, got {type(value)}")


def _check_rate(name: str, value: object) -> float:
    """Rates are fractions of the base (0.09 for 9 %), not percentages."""
    rate = _check_real(name, value)
    if not 0 <= rate <= 1:  # also rejects NaN
        raise InvalidConfiguration(
            f"{name} must be a fraction between 0 and 1 "
            f"(e.g. 0.09 for 9 %), got {value}"
        )
    return rate


@dataclass(frozen=True, slots=True)
class TaxConfig:
    """
    Configuration for tax and social security calculations.

    Instances are immutable: derive a variant with ``dataclasses.replace``
    (``replace(config, year=2026)``), which re-runs the validation.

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
    single_parent : bool
        Claim the Entlastungsbetrag für Alleinerziehende (§ 24b EStG), which
        reduces the taxable income. Opt-in, because not every unmarried
        parent qualifies: the child must live in the household and no other
        adult may share it. Requires ``is_married=False`` and
        ``num_children > 0``.

    Raises
    ------
    UnsupportedTaxYear
        If ``year`` is not covered by the bundled tax data
    InvalidConfiguration
        If a value is out of range (negative ``num_children``, a rate
        outside 0..1) or ``single_parent`` is combined with
        ``is_married=True`` or no children
    InvalidInputType
        If a value has the wrong type (a ``TypeError`` subclass)

    Examples
    --------
    >>> TaxConfig()
    >>> TaxConfig(year=2025, is_married=True, has_children=True)
    >>> TaxConfig(year=2026, is_married=True, num_children=2)
    >>> TaxConfig(church_tax=0.0)
    >>> TaxConfig(extra_health_insurance=0.019)  # cheap Krankenkasse
    >>> TaxConfig(num_children=1, single_parent=True)  # Alleinerziehende
    """

    year: int = 2025
    has_children: bool = False
    num_children: int = 0
    is_married: bool = False
    extra_health_insurance: float | None = None
    church_tax: float = 0.09
    single_parent: bool = False

    def __post_init__(self):
        """Validate and normalize configuration values."""
        # The dataclass is frozen; normalized values are stored like the
        # generated __init__ does.
        store = object.__setattr__
        year = _check_int("year", self.year)
        if year not in SUPPORTED_YEARS:
            raise UnsupportedTaxYear(
                f"year must be between {SUPPORTED_YEARS[0]} and "
                f"{SUPPORTED_YEARS[-1]}, got {year}"
            )
        store(self, "year", year)
        _check_bool("has_children", self.has_children)
        num_children = _check_int("num_children", self.num_children)
        if num_children < 0:
            raise InvalidConfiguration(
                f"num_children must be non-negative, got {num_children}"
            )
        store(self, "num_children", num_children)
        if num_children > 0:
            store(self, "has_children", True)
        _check_bool("is_married", self.is_married)
        if self.extra_health_insurance is not None:
            store(
                self,
                "extra_health_insurance",
                _check_rate("extra_health_insurance", self.extra_health_insurance),
            )
        store(self, "church_tax", _check_rate("church_tax", self.church_tax))
        _check_bool("single_parent", self.single_parent)
        if self.single_parent and (self.is_married or num_children == 0):
            raise InvalidConfiguration(
                "single_parent (Entlastungsbetrag für Alleinerziehende, "
                "§ 24b EStG) requires is_married=False and num_children > 0"
            )
