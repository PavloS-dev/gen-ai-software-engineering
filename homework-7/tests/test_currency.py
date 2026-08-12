from pipeline.currency import home_countries_for, is_valid_currency


def test_is_valid_currency_accepts_supported_codes():
    assert is_valid_currency("USD")
    assert is_valid_currency("eur")  # case-insensitive


def test_is_valid_currency_rejects_unsupported_code():
    assert not is_valid_currency("XYZ")


def test_is_valid_currency_rejects_non_string():
    assert not is_valid_currency(None)
    assert not is_valid_currency(123)


def test_home_countries_for_known_currency():
    assert home_countries_for("USD") == {"US"}


def test_home_countries_for_unknown_currency_returns_empty_set():
    assert home_countries_for("XYZ") == set()
