import math
from dataclasses import replace

from netto.config import TaxConfig
from netto.data_loader import child_benefits as CHILD_BENEFITS_DATA
from netto.data_loader import deductions as DEDUCTIONS_DATA
from netto.data_loader import tax_curve as TAX_CURVE_DATA


def get_marginal_tax_rate(
    taxable_income: float, config: TaxConfig | None = None
) -> float:
    """
    Calculate the marginal tax rate for a given taxable income.

    Parameters
    ----------
    taxable_income: float or int
        The taxable income for which the marginal tax rate should be calculated.
    config : TaxConfig, optional
        Tax configuration (uses default if not provided)

    Returns
    -------
    marginal_tax_rate: float
        The marginal tax rate for the given taxable income.

    Examples
    --------
    # Calculate marginal tax rate for a taxable income of 10000
    get_marginal_tax_rate(10000)
    """
    if config is None:
        config = TaxConfig()

    # Married couples (Ehegattensplitting): stretching the bracket boundaries
    # by 2 makes the marginal rate curve equivalent to 2 * tax(income / 2)
    splitting_factor = 2 if config.is_married else 1
    tax_curve = {
        bracket: {
            "step": data["step"] * splitting_factor,
            "rate": data["rate"],
        }
        for bracket, data in TAX_CURVE_DATA[config.year].items()
    }
    if taxable_income < tax_curve[0]["step"]:
        return 0
    elif taxable_income <= tax_curve[1]["step"]:
        return __calc_gradient(
            tax_curve[0]["step"],
            tax_curve[1]["step"],
            tax_curve[0]["rate"],
            tax_curve[1]["rate"],
            taxable_income,
        )
    elif taxable_income <= tax_curve[2]["step"]:
        return __calc_gradient(
            tax_curve[1]["step"],
            tax_curve[2]["step"],
            tax_curve[1]["rate"],
            tax_curve[2]["rate"],
            taxable_income,
        )
    elif taxable_income < tax_curve[3]["step"]:
        return tax_curve[2]["rate"]
    else:
        return tax_curve[3]["rate"]


def __calc_gradient(x_i: float, x_j: float, y_i: float, y_j: float, x: float) -> float:
    return (1 - (x_j - x) / (x_j - x_i)) * (y_j - y_i) + y_i


def calc_single_parent_relief(config: TaxConfig | None = None) -> float:
    """
    Entlastungsbetrag für Alleinerziehende (§ 24b EStG) for the configuration.

    A base amount plus an increase for the second and every further child.
    It is only granted with ``single_parent=True``; not every unmarried
    parent qualifies (the child must live in the household and no other
    adult may share it), so it is never applied automatically.

    Parameters
    ----------
    config : TaxConfig, optional
        Tax configuration (uses default if not provided)

    Returns
    -------
    float
        Yearly relief amount in EUR that reduces the taxable income; 0
        unless ``config.single_parent`` is set

    Examples
    --------
    >>> calc_single_parent_relief(
    ...     TaxConfig(year=2025, num_children=2, single_parent=True)
    ... )
    4500.0
    """
    if config is None:
        config = TaxConfig()
    if not config.single_parent:
        return 0.0
    data = CHILD_BENEFITS_DATA[config.year]
    return float(
        data["entlastungsbetrag_alleinerziehende"]
        + data["entlastungsbetrag_alleinerziehende_per_additional_child"]
        * (config.num_children - 1)
    )


def calc_taxable_income(
    salary: float,
    deductible_social_security: float,
    deductibles_other: float = 0,
    config: TaxConfig | None = None,
    partner_salary: float = 0,
) -> float:
    """
    Calculate the taxable income for a given salary and deductibles.

    Applies the year-specific employee lump-sum deduction
    (Arbeitnehmer-Pauschbetrag) per earner and the special expenses lump sum
    (Sonderausgaben-Pauschbetrag), which doubles for married couples under
    joint assessment. With ``config.single_parent`` the Entlastungsbetrag
    für Alleinerziehende (§ 24b EStG) is deducted as well.

    Parameters
    ----------
    salary: float or int
        The yearly salary for which the taxable income should be calculated.
    deductible_social_security: float or int
        The amount of deductible social security contributions
        (for both partners combined if partner_salary is given).
    deductibles_other: float or int, optional
        Other deductibles that reduce the taxable income (default is 0).
    config : TaxConfig, optional
        Tax configuration (uses default if not provided)
    partner_salary: float or int, optional
        Yearly salary of the spouse for jointly assessed couples (default is 0).

    Returns
    -------
    taxable_income: float
        The taxable income for the given salary and deductibles.

    Examples
    --------
    # Calculate taxable income for a salary of 50000 with deductible social security contributions of 1000 and no other deductibles
    calc_taxable_income(50000, 1000)

    # Calculate taxable income for a salary of 60000 with deductible social security contributions of 2000 and other deductibles of 500
    calc_taxable_income(60000, 2000, 500)
    """
    if config is None:
        config = TaxConfig()

    werbungskosten = DEDUCTIONS_DATA[config.year]["werbungskosten_pauschbetrag"]
    sonderausgaben = DEDUCTIONS_DATA[config.year]["sonderausgaben_pauschbetrag"] * (
        2 if config.is_married else 1
    )
    income = max(0, salary - werbungskosten)
    if partner_salary > 0:
        income += max(0, partner_salary - werbungskosten)
    return math.floor(
        max(
            0,
            income
            - calc_single_parent_relief(config)
            - deductible_social_security
            - sonderausgaben
            - deductibles_other,
        )
    )


def calc_income_tax(taxable_income: float, config: TaxConfig | None = None) -> float:
    """
    Calculate the income tax with the statutory tariff formula (§ 32a EStG).

    Follows the wording of the law: the taxable income is rounded down to
    full euros, the tariff formula of its zone is applied and the resulting
    tax is rounded down to full euros. Under joint assessment
    (Ehegattensplitting) the tax is twice the tax on half the joint taxable
    income (§ 32a Abs. 5 EStG).

    ``calc_netto`` uses ``calc_income_tax_by_integration`` instead, which is
    not rounded and can differ from this function by about one euro.

    Parameters
    ----------
    taxable_income: float or int
        The taxable income for which the income tax should be calculated.
    config : TaxConfig, optional
        Tax configuration (uses default if not provided)

    Returns
    -------
    income_tax: float
        The income tax in full euros.

    Examples
    --------
    >>> calc_income_tax(50000, TaxConfig(year=2025))
    10691.0
    """
    if config is None:
        config = TaxConfig()

    # Ehegattensplitting: tax the halved income at the single tariff, doubled
    if config.is_married:
        return 2 * calc_income_tax(
            taxable_income / 2, replace(config, is_married=False)
        )

    curve = TAX_CURVE_DATA[config.year]
    taxable_income = math.floor(taxable_income)
    if taxable_income <= curve[0]["step"]:
        return 0.0
    elif taxable_income <= curve[1]["step"]:
        y = (taxable_income - curve[0]["step"]) / 10000
        income_tax = (curve[1]["const"][0] * y + curve[1]["const"][1]) * y
    elif taxable_income <= curve[2]["step"]:
        z = (taxable_income - curve[1]["step"]) / 10000
        income_tax = (curve[2]["const"][0] * z + curve[2]["const"][1]) * z + curve[2][
            "const"
        ][2]
    elif taxable_income < curve[3]["step"]:
        income_tax = curve[2]["rate"] * taxable_income - curve[3]["const"][0]
    else:
        income_tax = curve[3]["rate"] * taxable_income - curve[3]["const"][1]
    # Rounded to 1e-6 first so that binary noise just below a full euro
    # (1234.9999999998) is not floored a whole euro too low.
    return float(math.floor(round(income_tax, 6)))


def calc_income_tax_with_progression(
    taxable_income: float,
    progression_income: float = 0,
    config: TaxConfig | None = None,
) -> float:
    """
    Income tax under the Progressionsvorbehalt (§ 32b EStG).

    Tax-free replacement benefits such as Elterngeld, Krankengeld or
    Arbeitslosengeld I are not taxed themselves, but they raise the tax
    RATE on the taxable income: the average rate of the tariff at
    ``taxable_income + progression_income`` is applied to
    ``taxable_income``. With ``progression_income`` 0 this is the plain
    tariff (``calc_income_tax_by_integration``).

    Parameters
    ----------
    taxable_income: float
        Taxable income (zvE)
    progression_income: float, optional
        Yearly tax-free benefits subject to the Progressionsvorbehalt
    config : TaxConfig, optional
        Tax configuration (uses defaults if not provided)

    Returns
    -------
    float
        Income tax amount

    Examples
    --------
    >>> calc_income_tax_with_progression(60000, progression_income=15000)
    """
    if progression_income <= 0:
        return calc_income_tax_by_integration(taxable_income, config)
    if taxable_income <= 0:
        return 0.0
    extended = taxable_income + progression_income
    special_rate = calc_income_tax_by_integration(extended, config) / extended
    return taxable_income * special_rate


def calc_income_tax_by_integration(
    taxable_income: float, config: TaxConfig | None = None
) -> float:
    """
    Calculate income tax by exact integration of the marginal tax rate curve.

    Parameters
    ----------
    taxable_income: float
        Taxable income
    config : TaxConfig, optional
        Tax configuration (uses defaults if not provided)

    Returns
    -------
    float
        Income tax amount

    Examples
    --------
    >>> calc_income_tax_by_integration(10000)
    """
    if config is None:
        config = TaxConfig()

    # The marginal rate is piecewise linear, so its integral is evaluated
    # exactly zone by zone (trapezoids) instead of by numerical quadrature,
    # which misses the jumps at the Grundfreibetrag and the top-rate step.
    splitting_factor = 2 if config.is_married else 1
    curve = TAX_CURVE_DATA[config.year]
    steps = [curve[i]["step"] * splitting_factor for i in range(4)]
    rates = [curve[i]["rate"] for i in range(4)]

    income_tax = 0.0
    # Progression zones: rate rises linearly between the bracket boundaries
    for lower, upper, rate_lower, rate_upper in (
        (steps[0], steps[1], rates[0], rates[1]),
        (steps[1], steps[2], rates[1], rates[2]),
    ):
        if taxable_income <= lower:
            return income_tax
        end = min(taxable_income, upper)
        rate_end = rate_lower + (rate_upper - rate_lower) * (end - lower) / (
            upper - lower
        )
        income_tax += (end - lower) * (rate_lower + rate_end) / 2
    # Proportional zones: 42% up to the top-rate step, 45% above
    if taxable_income > steps[2]:
        income_tax += (min(taxable_income, steps[3]) - steps[2]) * rates[2]
    if taxable_income > steps[3]:
        income_tax += (taxable_income - steps[3]) * rates[3]
    return income_tax
