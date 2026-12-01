import json

import pytest
from pydantic import ValidationError

import netto.data_loader as data_loader
from netto.data_loader import (
    ChildBenefits,
    Deductions,
    PensionFactor,
    SocialSecurity,
    SocialSecurityEntry,
    SoliCurve,
    TaxBracket,
    TaxCurve,
    correction_factor_pensions,
    deductions,
    load_all_deductions,
    load_all_pension_factors,
    load_all_social_security,
    load_all_soli,
    load_all_tax_curves,
    load_deductions,
    load_pension_factor,
    load_social_security,
    load_soli,
    load_tax_curve,
    social_security_curve,
    soli_curve,
    tax_curve,
)

# Tests for Pydantic Models


def test_tax_bracket_valid():
    """Test creating a valid TaxBracket"""
    bracket = TaxBracket(step=10000, rate=0.14, const=[100, 200])
    assert bracket.step == 10000
    assert bracket.rate == 0.14
    assert bracket.const == [100, 200]


def test_tax_bracket_no_const():
    """Test creating TaxBracket without const"""
    bracket = TaxBracket(step=10000, rate=0.0)
    assert bracket.step == 10000
    assert bracket.rate == 0.0
    assert bracket.const is None


def test_tax_bracket_invalid_step():
    """Test that TaxBracket rejects invalid step values"""
    with pytest.raises(ValidationError):
        TaxBracket(step=0, rate=0.14)  # step must be > 0
    with pytest.raises(ValidationError):
        TaxBracket(step=-100, rate=0.14)  # negative not allowed


def test_tax_bracket_invalid_rate():
    """Test that TaxBracket rejects invalid rate values"""
    with pytest.raises(ValidationError):
        TaxBracket(step=10000, rate=-0.1)  # negative not allowed
    with pytest.raises(ValidationError):
        TaxBracket(step=10000, rate=1.5)  # > 1 not allowed


def test_tax_bracket_empty_const():
    """Test that TaxBracket rejects empty const array"""
    with pytest.raises(ValidationError):
        TaxBracket(step=10000, rate=0.14, const=[])


def test_tax_curve_valid():
    """Test creating a valid TaxCurve"""
    curve = TaxCurve(
        year=2022,
        brackets={
            "0": TaxBracket(step=10347, rate=0.0),
            "1": TaxBracket(step=14927, rate=0.14, const=[995.21, 1400]),
            "2": TaxBracket(step=58597, rate=0.2397, const=[208.85, 2397, 950.96]),
            "3": TaxBracket(step=277826, rate=0.42, const=[0.42, 9336.45]),
        },
    )
    assert curve.year == 2022
    assert len(curve.brackets) == 4


def test_tax_curve_invalid_brackets():
    """Test that TaxCurve requires exactly 4 brackets"""
    with pytest.raises(ValidationError):
        TaxCurve(
            year=2022,
            brackets={
                "0": TaxBracket(step=10000, rate=0.0),
                "1": TaxBracket(step=20000, rate=0.14),
            },
        )


def test_tax_curve_invalid_year():
    """Test that TaxCurve validates year range"""
    with pytest.raises(ValidationError):
        TaxCurve(
            year=2015,  # Too early
            brackets={
                "0": TaxBracket(step=10000, rate=0.0),
                "1": TaxBracket(step=20000, rate=0.14),
                "2": TaxBracket(step=30000, rate=0.24),
                "3": TaxBracket(step=40000, rate=0.42),
            },
        )


def test_social_security_entry_valid():
    """Test creating a valid SocialSecurityEntry"""
    entry = SocialSecurityEntry(limit=84600, rate=0.093)
    assert entry.limit == 84600
    assert entry.rate == 0.093
    assert entry.extra is None


def test_social_security_entry_with_extra():
    """Test creating SocialSecurityEntry with extra rate"""
    entry = SocialSecurityEntry(limit=58050, rate=0.073, extra=0.0035)
    assert entry.limit == 58050
    assert entry.rate == 0.073
    assert entry.extra == 0.0035


def test_social_security_entry_invalid_limit():
    """Test that SocialSecurityEntry validates limit"""
    with pytest.raises(ValidationError):
        SocialSecurityEntry(limit=0, rate=0.093)  # Must be > 0
    with pytest.raises(ValidationError):
        SocialSecurityEntry(limit=-1000, rate=0.093)  # Negative not allowed


def test_social_security_valid():
    """Test creating a valid SocialSecurity"""
    social_sec = SocialSecurity(
        year=2022,
        pension=SocialSecurityEntry(limit=84600, rate=0.093),
        unemployment=SocialSecurityEntry(limit=84600, rate=0.012),
        health=SocialSecurityEntry(limit=58050, rate=0.073, extra=0.007),
        nursing=SocialSecurityEntry(limit=58050, rate=0.01525, extra=0.0035),
    )
    assert social_sec.year == 2022
    assert social_sec.pension.limit == 84600
    assert social_sec.health.extra == 0.007


def test_soli_curve_valid():
    """Test creating a valid SoliCurve"""
    soli = SoliCurve(
        year=2022, start_taxable_income=16956, start_fraction=0.119, end_rate=0.055
    )
    assert soli.year == 2022
    assert soli.start_taxable_income == 16956
    assert soli.start_fraction == 0.119
    assert soli.end_rate == 0.055


def test_pension_factor_valid():
    """Test creating a valid PensionFactor"""
    factor = PensionFactor(year=2022, factor=0.88)
    assert factor.year == 2022
    assert factor.factor == 0.88


def test_pension_factor_invalid_factor():
    """Test that PensionFactor validates factor range"""
    with pytest.raises(ValidationError):
        PensionFactor(year=2022, factor=-0.1)  # Negative not allowed
    with pytest.raises(ValidationError):
        PensionFactor(year=2022, factor=1.5)  # > 1 not allowed


def test_deductions_valid():
    """Test creating a valid Deductions model"""
    deductions_model = Deductions(
        year=2022, werbungskosten_pauschbetrag=1200, sonderausgaben_pauschbetrag=36
    )
    assert deductions_model.year == 2022
    assert deductions_model.werbungskosten_pauschbetrag == 1200
    assert deductions_model.sonderausgaben_pauschbetrag == 36


def test_deductions_invalid_values():
    """Test that Deductions rejects negative values"""
    with pytest.raises(ValidationError):
        Deductions(
            year=2022, werbungskosten_pauschbetrag=-1, sonderausgaben_pauschbetrag=36
        )
    with pytest.raises(ValidationError):
        Deductions(
            year=2022, werbungskosten_pauschbetrag=1200, sonderausgaben_pauschbetrag=-1
        )


# Tests for individual load functions


@pytest.mark.parametrize("year", list(range(2018, 2033)))
def test_load_tax_curve(year):
    """Test loading tax curve for available years"""
    curve = load_tax_curve(year)
    assert isinstance(curve, dict)
    assert len(curve) == 4
    assert all(k in [0, 1, 2, 3] for k in curve.keys())
    assert all("step" in v and "rate" in v for v in curve.values())


def test_load_tax_curve_missing_year():
    """Test that loading tax curve for missing year raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        load_tax_curve(2035)


@pytest.mark.parametrize("year", list(range(2018, 2033)))
def test_load_social_security(year):
    """Test loading social security for available years"""
    social_sec = load_social_security(year)
    assert isinstance(social_sec, dict)
    assert "pension" in social_sec
    assert "unemployment" in social_sec
    assert "health" in social_sec
    assert "nursing" in social_sec


def test_load_social_security_not_implemented():
    """Test that loading social security for a year without data raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        load_social_security(2033)


def test_load_social_security_missing_year():
    """Test that loading social security for missing year raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        load_social_security(2015)


@pytest.mark.parametrize("year", list(range(2018, 2033)))
def test_load_soli(year):
    """Test loading solidarity tax data for available years"""
    soli = load_soli(year)
    assert isinstance(soli, dict)
    assert "start_taxable_income" in soli
    assert "start_fraction" in soli
    assert "end_rate" in soli


def test_load_soli_missing_year():
    """Test that loading soli for missing year raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        load_soli(2035)


@pytest.mark.parametrize("year", list(range(2018, 2033)))
def test_load_pension_factor(year):
    """Test loading pension factor for available years"""
    factor = load_pension_factor(year)
    assert isinstance(factor, float)
    assert 0 <= factor <= 1


def test_load_pension_factor_missing_year():
    """Test that loading pension factor for missing year raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        load_pension_factor(2035)


@pytest.mark.parametrize(
    "year,expected_werbungskosten",
    [
        (2018, 1000),
        (2019, 1000),
        (2020, 1000),
        (2021, 1000),
        (2022, 1200),
        (2023, 1230),
        (2024, 1230),
        (2025, 1230),
        (2026, 1230),
    ],
)
def test_load_deductions(year, expected_werbungskosten):
    """Test loading deductions with year-specific Werbungskosten-Pauschbetrag"""
    deductions_data = load_deductions(year)
    assert deductions_data["werbungskosten_pauschbetrag"] == expected_werbungskosten
    assert deductions_data["sonderausgaben_pauschbetrag"] == 36


def test_load_deductions_missing_year():
    """Test that loading deductions for missing year raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        load_deductions(2035)


# Tests for bulk load functions


def test_load_all_tax_curves():
    """Test loading all tax curves"""
    curves = load_all_tax_curves()
    assert isinstance(curves, dict)
    assert len(curves) >= 8  # At least 2018-2025
    for year, curve in curves.items():
        assert isinstance(year, int)
        assert isinstance(curve, dict)
        assert len(curve) == 4


def test_load_all_social_security():
    """Test loading all social security data"""
    social_security_data = load_all_social_security()
    assert isinstance(social_security_data, dict)
    assert len(social_security_data) >= 15  # At least 2018-2032


def test_load_all_soli():
    """Test loading all solidarity tax data"""
    soli_data = load_all_soli()
    assert isinstance(soli_data, dict)
    assert len(soli_data) >= 8  # At least 2018-2025
    for year, soli in soli_data.items():
        assert isinstance(year, int)
        assert isinstance(soli, dict)


def test_load_all_pension_factors():
    """Test loading all pension factors"""
    factors = load_all_pension_factors()
    assert isinstance(factors, dict)
    assert len(factors) >= 8  # At least 2018-2025
    for year, factor in factors.items():
        assert isinstance(year, int)
        assert isinstance(factor, float)
        assert 0 <= factor <= 1


# Tests for module-level variables


def test_module_tax_curve():
    """Test that tax_curve is loaded at module level"""
    assert isinstance(tax_curve, dict)
    assert len(tax_curve) >= 8
    assert 2022 in tax_curve
    assert len(tax_curve[2022]) == 4


def test_module_social_security_curve():
    """Test that social_security_curve is loaded at module level"""
    assert isinstance(social_security_curve, dict)
    assert len(social_security_curve) >= 8
    assert 2022 in social_security_curve
    assert "pension" in social_security_curve[2022]


def test_module_soli_curve():
    """Test that soli_curve is loaded at module level"""
    assert isinstance(soli_curve, dict)
    assert len(soli_curve) >= 8
    assert 2022 in soli_curve
    assert "start_taxable_income" in soli_curve[2022]


def test_module_correction_factor_pensions():
    """Test that correction_factor_pensions is loaded at module level"""
    assert isinstance(correction_factor_pensions, dict)
    assert len(correction_factor_pensions) >= 8
    assert 2022 in correction_factor_pensions
    assert isinstance(correction_factor_pensions[2022], float)


def test_load_all_deductions():
    """Test loading all deductions data"""
    deductions_data = load_all_deductions()
    assert isinstance(deductions_data, dict)
    assert len(deductions_data) >= 15  # At least 2018-2032
    for year, entry in deductions_data.items():
        assert isinstance(year, int)
        assert "werbungskosten_pauschbetrag" in entry
        assert "sonderausgaben_pauschbetrag" in entry


def test_module_deductions():
    """Test that deductions is loaded at module level"""
    assert isinstance(deductions, dict)
    assert 2022 in deductions
    assert deductions[2022]["werbungskosten_pauschbetrag"] == 1200


# Integration tests


def test_tax_curve_structure_2022():
    """Test that 2022 tax curve has expected structure"""
    curve_2022 = load_tax_curve(2022)

    # Bracket 0: Basic allowance
    assert curve_2022[0]["step"] == 10347
    assert curve_2022[0]["rate"] == 0.14

    # Bracket 1: Progressive zone 1
    assert curve_2022[1]["step"] == 14926
    assert curve_2022[1]["rate"] == 0.2397
    assert curve_2022[1]["const"] is not None

    # Bracket 2: Progressive zone 2
    assert curve_2022[2]["step"] == 58596
    assert curve_2022[2]["rate"] == 0.42
    assert curve_2022[2]["const"] is not None

    # Bracket 3: Top rate
    assert curve_2022[3]["step"] == 277826
    assert curve_2022[3]["rate"] == 0.45


def test_social_security_structure_2022():
    """Test that 2022 social security has expected structure"""
    ss_2022 = load_social_security(2022)

    # Pension insurance
    assert ss_2022["pension"]["limit"] == 84600
    assert ss_2022["pension"]["rate"] == 0.093

    # Health insurance
    assert ss_2022["health"]["limit"] == 58050
    assert ss_2022["health"]["rate"] == 0.073

    # Nursing insurance
    assert ss_2022["nursing"]["limit"] == 58050
    assert ss_2022["nursing"]["rate"] == 0.01525


def test_soli_structure_2022():
    """Test that 2022 soli has expected structure"""
    soli_2022 = load_soli(2022)

    assert soli_2022["start_taxable_income"] == 16956
    assert soli_2022["start_fraction"] == 0.119
    assert soli_2022["end_rate"] == 0.055


def test_pension_factor_value_2022():
    """Test that 2022 pension factor has expected value"""
    factor_2022 = load_pension_factor(2022)

    assert factor_2022 == 0.88


def test_supported_years_cover_all_datasets():
    from netto import data_loader

    assert data_loader.SUPPORTED_YEARS == tuple(range(2018, 2033))
    for dataset in (
        data_loader.tax_curve,
        data_loader.social_security_curve,
        data_loader.soli_curve,
        data_loader.correction_factor_pensions,
        data_loader.deductions,
        data_loader.child_benefits,
    ):
        assert tuple(sorted(dataset)) == data_loader.SUPPORTED_YEARS


def test_missing_year_file_fails_loudly(monkeypatch):
    """A year missing from one data directory must not pass silently"""
    from netto import data_loader

    incomplete = {
        year: value
        for year, value in data_loader.child_benefits.items()
        if year != 2030
    }
    monkeypatch.setattr(data_loader, "child_benefits", incomplete)
    with pytest.raises(FileNotFoundError, match="children.*2030"):
        data_loader._get_supported_years()


def _valid_brackets():
    return {
        "0": {"step": 10000, "rate": 0.14, "const": None},
        "1": {"step": 15000, "rate": 0.24, "const": [1000, 1400]},
        "2": {"step": 60000, "rate": 0.42, "const": [200, 2397, 900]},
        "3": {"step": 270000, "rate": 0.45, "const": [9000, 17000]},
    }


def test_tax_curve_rejects_unordered_steps():
    brackets = _valid_brackets()
    brackets["2"]["step"] = 12000
    with pytest.raises(ValidationError, match="strictly increasing"):
        TaxCurve(year=2022, brackets=brackets)


def test_tax_curve_rejects_wrong_number_of_coefficients():
    brackets = _valid_brackets()
    brackets["2"]["const"] = [200, 2397]
    with pytest.raises(ValidationError, match="const coefficients"):
        TaxCurve(year=2022, brackets=brackets)


def test_loader_rejects_file_whose_year_disagrees_with_its_name(tmp_path, monkeypatch):
    (tmp_path / "soli").mkdir()
    (tmp_path / "soli" / "2022.json").write_text(
        json.dumps(
            {
                "year": 2021,
                "start_taxable_income": 16956,
                "start_fraction": 0.119,
                "end_rate": 0.055,
            }
        )
    )
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path)
    with pytest.raises(ValueError, match="declares year 2021"):
        load_soli(2022)


@pytest.mark.parametrize("year", data_loader.SUPPORTED_YEARS)
def test_top_bracket_coefficients_are_consistent(year):
    """The 42 % and 45 % zones must meet (within a cent) at the top step."""
    curve = tax_curve[year]
    below, above = curve[3]["const"]
    step = curve[3]["step"]
    assert (
        abs((curve[2]["rate"] * step - below) - (curve[3]["rate"] * step - above))
        < 0.05
    )


def _social_security_json(**overrides):
    data = {
        "year": 2022,
        "pension": {"limit": 84600, "rate": 0.093},
        "unemployment": {"limit": 84600, "rate": 0.012},
        "health": {"limit": 58050, "rate": 0.073, "extra": 0.013},
        "nursing": {"limit": 58050, "rate": 0.01525, "extra": 0.0035},
    }
    data.update(overrides)
    return data


@pytest.mark.parametrize("field", ["health", "nursing"])
def test_social_security_requires_extra_for_health_and_nursing(field):
    """A missing extra used to surface as a TypeError deep in calc_netto."""
    data = _social_security_json()
    del data[field]["extra"]
    with pytest.raises(ValidationError, match=rf"{field}\.extra"):
        SocialSecurity(**data)


def test_social_security_extra_stays_optional_for_pension_and_unemployment():
    social_sec = SocialSecurity(**_social_security_json())
    assert social_sec.pension.extra is None
    assert social_sec.unemployment.extra is None


@pytest.mark.parametrize("field", ["health", "nursing"])
def test_loader_names_file_and_field_of_a_missing_extra(field, tmp_path, monkeypatch):
    data = _social_security_json()
    del data[field]["extra"]
    (tmp_path / "social_security").mkdir()
    (tmp_path / "social_security" / "2022.json").write_text(json.dumps(data))
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path)
    with pytest.raises(ValueError, match=rf"(?s)2022\.json.*{field}\.extra") as excinfo:
        data_loader.load_social_security(2022)
    assert "social_security" in str(excinfo.value)


def test_loader_names_the_file_of_any_invalid_data(tmp_path, monkeypatch):
    (tmp_path / "pension_factors").mkdir()
    (tmp_path / "pension_factors" / "2022.json").write_text(
        json.dumps({"year": 2022, "factor": 1.5})
    )
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path)
    with pytest.raises(ValueError, match=r"(?s)pension_factors.2022\.json.*factor"):
        data_loader.load_pension_factor(2022)


def test_models_have_no_hard_coded_last_year():
    """Supported years come from the files present, not from the models."""
    assert PensionFactor(year=2040, factor=1.0).year == 2040
    assert SocialSecurity(**_social_security_json(year=2050)).year == 2050
    assert TaxCurve(year=2036, brackets=_valid_brackets()).year == 2036


def test_a_year_beyond_2035_loads_from_a_data_directory(tmp_path, monkeypatch):
    (tmp_path / "soli").mkdir()
    (tmp_path / "soli" / "2040.json").write_text(
        json.dumps(
            {
                "year": 2040,
                "start_taxable_income": 25000,
                "start_fraction": 0.119,
                "end_rate": 0.055,
            }
        )
    )
    (tmp_path / "soli" / "notes.txt").write_text("ignored")
    (tmp_path / "soli" / "draft.json").write_text("{}")
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path)
    assert data_loader._available_years("soli") == [2040]
    assert data_loader.load_all_soli()[2040]["start_taxable_income"] == 25000


@pytest.mark.parametrize("year", data_loader.SUPPORTED_YEARS)
def test_child_benefits_include_single_parent_relief(year):
    benefits = data_loader.child_benefits[year]
    expected = 1908 if year < 2020 else 4008 if year < 2023 else 4260
    assert benefits["entlastungsbetrag_alleinerziehende"] == expected
    assert benefits["entlastungsbetrag_alleinerziehende_per_additional_child"] == 240


def test_child_benefits_model_requires_single_parent_relief():
    with pytest.raises(ValidationError, match="entlastungsbetrag_alleinerziehende"):
        ChildBenefits(
            year=2026, kindergeld_per_child=3108, kinderfreibetrag_per_child=9756
        )


def test_package_data_loads_from_a_zip_archive(tmp_path):
    """DATA_DIR uses importlib.resources, so a zipped package still works."""
    import subprocess
    import sys
    import zipfile
    from pathlib import Path

    import netto

    package_dir = Path(netto.__file__).parent
    archive = tmp_path / "netto.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for path in sorted(package_dir.rglob("*")):
            if path.suffix in {".py", ".json"}:
                zf.write(path, Path("netto") / path.relative_to(package_dir))
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]); "
        "import netto; from netto import data_loader; "
        "assert netto.__file__.startswith(sys.argv[1]), netto.__file__; "
        "print(len(data_loader.SUPPORTED_YEARS), netto.calc_netto(50000))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code, str(archive)],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == [
        str(len(data_loader.SUPPORTED_YEARS)),
        str(netto.calc_netto(50000)),
    ]
