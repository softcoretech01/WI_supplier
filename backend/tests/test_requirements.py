from decimal import Decimal
from app.whatsapp_automation.requirements import (
    normalize_phone, phones_match, parse_money, parse_int, parse_year_range,
    extract_requirements, requirement_summary,
)


def test_normalize_phone_variants():
    assert normalize_phone("+91 98433 15849") == "919843315849"
    assert normalize_phone("098433 15849") == "919843315849"   # trunk 0 + 10 digit
    assert normalize_phone("9843315849") == "919843315849"     # 10-digit gets cc
    assert normalize_phone("0091-9843315849") == "919843315849"
    assert normalize_phone("") == ""
    assert normalize_phone(None) == ""


def test_phones_match_by_last10():
    assert phones_match("+91 98433 15849", "9843315849")
    assert phones_match("919843315849", "0 98433 15849")
    assert not phones_match("919843315849", "919999999999")
    assert not phones_match("", "919843315849")


def test_parse_money_indian_units():
    assert parse_money("45 lakhs") == Decimal("4500000")
    assert parse_money("₹48 Lakhs") == Decimal("4800000")
    assert parse_money("1.2 cr") == Decimal("12000000")
    assert parse_money("500k") == Decimal("500000")
    assert parse_money("4500000") == Decimal("4500000")
    assert parse_money("4,500,000") == Decimal("4500000")
    assert parse_money("2 crore") == Decimal("20000000")
    assert parse_money("no idea") is None
    assert parse_money("") is None


def test_parse_int_and_year_range():
    assert parse_int("12 machines") == 12
    assert parse_int("qty: 3") == 3
    assert parse_int("none") is None
    assert parse_year_range("1986-1989") == (1986, 1989)
    assert parse_year_range("1995") == (1995, 1995)
    assert parse_year_range("year 2001 to 2004") == (2001, 2004)
    assert parse_year_range("any") == (None, None)


def test_extract_requirements_full():
    answers = {
        "machine_type": "Sulzer Rapier",
        "model": "Dobby",
        "width": "190",
        "year": "1986-1989",
        "quantity": "12",
        "budget": "45 lakhs",
        "location": "Coimbatore",
    }
    req = extract_requirements(answers)
    assert req["machine_type"] == "Sulzer Rapier"
    assert req["model"] == "Dobby"
    assert req["width"] == 190
    assert req["year_from"] == 1986 and req["year_to"] == 1989
    assert req["quantity"] == 12
    assert req["budget_max"] == 4500000.0
    assert req["location_text"] == "Coimbatore"


def test_extract_requirements_sparse():
    req = extract_requirements({"machine_type": "Picanol", "quantity": "2"})
    assert req["machine_type"] == "Picanol"
    assert req["model"] is None
    assert req["budget_max"] is None
    assert req["width"] is None


def test_requirement_summary_readable():
    req = extract_requirements({
        "machine_type": "Sulzer", "model": "Projectile", "quantity": "6",
        "budget": "28 lakhs", "location": "Surat",
    })
    s = requirement_summary(req)
    assert "Sulzer" in s and "Projectile" in s and "qty 6" in s
