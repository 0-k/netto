"""
Exception hierarchy of the netto library.

All exceptions derive from :class:`NettoError`. The specific ones also
derive from :class:`ValueError` (or, for :class:`InvalidInputType`, from
:class:`TypeError`), so code that caught the built-in exceptions before
these classes existed keeps working.
"""


class NettoError(Exception):
    """Base exception for the netto library."""


class UnsupportedTaxYear(NettoError, ValueError):
    """The tax year is not covered by the bundled tax data."""


class InvalidSalary(NettoError, ValueError):
    """A monetary input (salary, deductibles, net income) is invalid."""


class InvalidConfiguration(NettoError, ValueError):
    """A configuration value or combination of arguments is invalid."""


class InvalidInputType(NettoError, TypeError):
    """An argument has the wrong type (e.g. a string where a number is due)."""
