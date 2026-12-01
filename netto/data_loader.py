"""
Data loader for tax and social security data.

This module loads tax data from JSON files and provides validation
using Pydantic models. All data is organized in individual yearly files
for better maintainability and auditability.

The loaded data is exposed as module-level variables for easy import:
- tax_curve: Tax brackets by year
- social_security_curve: Social security rates by year
- soli_curve: Solidarity tax parameters by year
- correction_factor_pensions: Pension deduction factors by year
- deductions: Lump-sum deductions (Pauschbeträge) by year
- child_benefits: Kindergeld and Kinderfreibetrag by year
- SUPPORTED_YEARS: Years for which all of the above are available
"""

import json
from importlib.resources import files

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

# The bundled data directory as an importlib.resources Traversable, so the
# data is also found when the package is imported from a zip archive.
DATA_DIR = files("netto") / "data"


def _available_years(subdirectory: str) -> list[int]:
    """Years for which ``netto/data/<subdirectory>/<year>.json`` exists."""
    years = []
    for entry in DATA_DIR.joinpath(subdirectory).iterdir():
        stem, dot, suffix = entry.name.rpartition(".")
        if dot and suffix == "json" and stem.isdigit():
            years.append(int(stem))
    return sorted(years)


def _read_validated(subdirectory: str, year: int, model: type[BaseModel], label: str):
    """Read ``<subdirectory>/<year>.json`` and validate it against ``model``."""
    file_path = DATA_DIR.joinpath(subdirectory, f"{year}.json")
    if not file_path.is_file():
        raise FileNotFoundError(f"{label} not found for year {year}")
    try:
        data = model(**json.loads(file_path.read_text(encoding="utf-8")))
    except ValidationError as error:
        # Name the file: pydantic only reports the field
        raise ValueError(f"Invalid data file {file_path}: {error}") from error
    if data.year != year:
        raise ValueError(
            f"{file_path} declares year {data.year}, expected {year} "
            "(file name and content must agree)"
        )
    return data


class TaxBracket(BaseModel):
    step: float = Field(gt=0, description="Income threshold for this bracket")
    rate: float = Field(ge=0, le=1, description="Tax rate for this bracket")
    const: list[float] | None = Field(
        default=None, description="Polynomial coefficients"
    )

    @field_validator("const")
    @classmethod
    def validate_const_length(cls, v, info):
        if v is not None and len(v) == 0:
            raise ValueError("const array cannot be empty")
        return v


class TaxCurve(BaseModel):
    year: int = Field(ge=2018, description="Tax year")
    brackets: dict[str, TaxBracket] = Field(description="Tax brackets (0-3)")

    @field_validator("brackets")
    @classmethod
    def validate_brackets(cls, v):
        if set(v.keys()) != {"0", "1", "2", "3"}:
            raise ValueError("Tax curve must have exactly 4 brackets (0-3)")
        ordered = [v[key] for key in ("0", "1", "2", "3")]
        for lower, upper in zip(ordered, ordered[1:], strict=False):
            if not (lower.step < upper.step and lower.rate <= upper.rate):
                raise ValueError(
                    "Tax bracket steps must be strictly increasing and "
                    "rates non-decreasing from bracket 0 to 3"
                )
        # Bracket 0 has no formula; 1 and 3 take two coefficients, 2 three
        for key, length in (("0", 0), ("1", 2), ("2", 3), ("3", 2)):
            if len(v[key].const or []) != length:
                raise ValueError(
                    f"Tax bracket {key} needs {length} const coefficients, "
                    f"got {v[key].const}"
                )
        return v


class SocialSecurityEntry(BaseModel):
    limit: float = Field(gt=0, description="Income limit for this contribution")
    rate: float = Field(ge=0, le=1, description="Contribution rate")
    extra: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Extra rate (average Zusatzbeitrag for health, "
        "childless surcharge for nursing)",
    )


class SocialSecurity(BaseModel):
    year: int = Field(ge=2018, description="Tax year")
    pension: SocialSecurityEntry
    unemployment: SocialSecurityEntry
    health: SocialSecurityEntry
    nursing: SocialSecurityEntry

    @model_validator(mode="after")
    def require_extra_rates(self):
        """``extra`` is optional per entry but mandatory for health/nursing."""
        for field, meaning in (
            ("health", "average Zusatzbeitrag"),
            ("nursing", "childless surcharge"),
        ):
            if getattr(self, field).extra is None:
                raise ValueError(f"{field}.extra ({meaning}) is required")
        return self


class SoliCurve(BaseModel):
    year: int = Field(ge=2018, description="Tax year")
    start_taxable_income: float = Field(
        gt=0, description="Income threshold where soli starts"
    )
    start_fraction: float = Field(
        ge=0, le=1, description="Starting fraction for progressive phase-in"
    )
    end_rate: float = Field(ge=0, le=1, description="Maximum soli rate")


class PensionFactor(BaseModel):
    year: int = Field(ge=2018, description="Tax year")
    factor: float = Field(ge=0, le=1, description="Pension deduction factor")


class Deductions(BaseModel):
    year: int = Field(ge=2018, description="Tax year")
    werbungskosten_pauschbetrag: float = Field(
        ge=0, description="Employee lump-sum deduction (Arbeitnehmer-Pauschbetrag)"
    )
    sonderausgaben_pauschbetrag: float = Field(
        ge=0, description="Special expenses lump sum per person"
    )


class ChildBenefits(BaseModel):
    year: int = Field(ge=2018, description="Tax year")
    kindergeld_per_child: float = Field(
        ge=0, description="Yearly Kindergeld per child (first/second child rate)"
    )
    kinderfreibetrag_per_child: float = Field(
        ge=0,
        description="Yearly child allowance per child incl. BEA, both parents",
    )
    entlastungsbetrag_alleinerziehende: float = Field(
        ge=0,
        description="Yearly relief for single parents with one child (§ 24b EStG)",
    )
    entlastungsbetrag_alleinerziehende_per_additional_child: float = Field(
        ge=0,
        description="Increase of the single parent relief per further child",
    )


def load_tax_curve(year: int) -> dict[int, dict]:
    """
    Load tax curve for a specific year.

    Parameters
    ----------
    year : int
        Tax year to load

    Returns
    -------
    dict
        Tax curve data as dictionary with integer keys (0-3)

    Examples
    --------
    >>> curve = load_tax_curve(2022)
    >>> curve[0]['step']
    10347
    """
    data = _read_validated("tax_curves", year, TaxCurve, "Tax curve data")
    # Integer bracket keys (JSON object keys are strings)
    return {int(k): v.model_dump() for k, v in data.brackets.items()}


def load_social_security(year: int) -> dict:
    """
    Load social security data for a specific year.

    Parameters
    ----------
    year : int
        Tax year to load

    Returns
    -------
    dict
        Social security data

    Examples
    --------
    >>> social_sec = load_social_security(2022)
    >>> social_sec['pension']['limit']
    84600
    """
    data = _read_validated(
        "social_security", year, SocialSecurity, "Social security data"
    )
    return data.model_dump(exclude={"year"})


def load_soli(year: int) -> dict:
    """
    Load solidarity tax data for a specific year.

    Parameters
    ----------
    year : int
        Tax year to load

    Returns
    -------
    dict
        Soli data

    Examples
    --------
    >>> soli = load_soli(2022)
    >>> soli['end_rate']
    0.055
    """
    data = _read_validated("soli", year, SoliCurve, "Soli data")
    return data.model_dump(exclude={"year"})


def load_pension_factor(year: int) -> float:
    """
    Load pension correction factor for a specific year.

    Parameters
    ----------
    year : int
        Tax year to load

    Returns
    -------
    float
        Pension correction factor

    Examples
    --------
    >>> factor = load_pension_factor(2022)
    >>> factor
    0.88
    """
    data = _read_validated("pension_factors", year, PensionFactor, "Pension factor")
    return data.factor


def load_deductions(year: int) -> dict:
    """
    Load lump-sum deductions (Pauschbeträge) for a specific year.

    Parameters
    ----------
    year : int
        Tax year to load

    Returns
    -------
    dict
        Deductions data

    Examples
    --------
    >>> deductions = load_deductions(2022)
    >>> deductions['werbungskosten_pauschbetrag']
    1200.0
    """
    data = _read_validated("deductions", year, Deductions, "Deductions data")
    return data.model_dump(exclude={"year"})


def load_child_benefits(year: int) -> dict:
    """
    Load child benefits data (Kindergeld, Kinderfreibetrag) for a specific year.

    Parameters
    ----------
    year : int
        Tax year to load

    Returns
    -------
    dict
        Child benefits data

    Examples
    --------
    >>> benefits = load_child_benefits(2026)
    >>> benefits['kindergeld_per_child']
    3108.0
    """
    data = _read_validated("children", year, ChildBenefits, "Child benefits data")
    return data.model_dump(exclude={"year"})


def load_all_tax_curves() -> dict[int, dict[int, dict]]:
    """
    Load tax curves for all available years.

    Returns
    -------
    dict
        Tax curves for all years
    """
    return {year: load_tax_curve(year) for year in _available_years("tax_curves")}


def load_all_social_security() -> dict[int, dict]:
    """
    Load social security data for all available years.

    Returns
    -------
    dict
        Social security data for all years
    """
    return {
        year: load_social_security(year) for year in _available_years("social_security")
    }


def load_all_soli() -> dict[int, dict]:
    """
    Load solidarity tax data for all available years.

    Returns
    -------
    dict
        Soli data for all years
    """
    return {year: load_soli(year) for year in _available_years("soli")}


def load_all_pension_factors() -> dict[int, float]:
    """
    Load pension correction factors for all available years.

    Returns
    -------
    dict
        Pension correction factors for all years
    """
    return {
        year: load_pension_factor(year) for year in _available_years("pension_factors")
    }


def load_all_deductions() -> dict[int, dict]:
    """
    Load lump-sum deductions for all available years.

    Returns
    -------
    dict
        Deductions data for all years
    """
    return {year: load_deductions(year) for year in _available_years("deductions")}


def load_all_child_benefits() -> dict[int, dict]:
    """
    Load child benefits data for all available years.

    Returns
    -------
    dict
        Child benefits data for all years
    """
    return {year: load_child_benefits(year) for year in _available_years("children")}


# Load all data at module import time and expose as module-level variables
tax_curve = load_all_tax_curves()
social_security_curve = load_all_social_security()
soli_curve = load_all_soli()
correction_factor_pensions = load_all_pension_factors()
deductions = load_all_deductions()
child_benefits = load_all_child_benefits()


def _get_supported_years() -> tuple[int, ...]:
    """Years covered by every dataset; fail loudly if the datasets differ."""
    datasets = {
        "tax_curves": tax_curve,
        "social_security": social_security_curve,
        "soli": soli_curve,
        "pension_factors": correction_factor_pensions,
        "deductions": deductions,
        "children": child_benefits,
    }
    all_years = set().union(*datasets.values())
    incomplete = {
        name: sorted(all_years - set(data))
        for name, data in datasets.items()
        if all_years - set(data)
    }
    if incomplete:
        raise FileNotFoundError(
            "Tax data is incomplete, every year needs a file in each data "
            f"directory. Missing years by directory: {incomplete}"
        )
    return tuple(sorted(all_years))


SUPPORTED_YEARS = _get_supported_years()
