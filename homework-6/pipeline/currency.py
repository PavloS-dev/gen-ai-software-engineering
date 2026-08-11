"""ISO 4217 currency validation.

Only a curated subset of ISO 4217 is enforced here (the currencies that appear
in real-world retail/wire transfers this pipeline is expected to see). Extend
`SUPPORTED_CURRENCIES` if a new currency needs to be accepted.
"""

SUPPORTED_CURRENCIES = frozenset(
    {
        "USD",
        "EUR",
        "GBP",
        "JPY",
        "CAD",
        "AUD",
        "CHF",
        "CNY",
        "NZD",
        "SEK",
        "NOK",
        "DKK",
    }
)

# Rough "home" country/countries for each supported currency, used by the fraud
# detector's cross-border heuristic. Not exhaustive — currencies without a
# useful single-country mapping (e.g. EUR) list the common Eurozone members.
CURRENCY_HOME_COUNTRIES = {
    "USD": {"US"},
    "EUR": {"DE", "FR", "IT", "ES", "NL", "BE", "AT", "IE", "PT", "FI", "GR", "LU"},
    "GBP": {"GB"},
    "JPY": {"JP"},
    "CAD": {"CA"},
    "AUD": {"AU"},
    "CHF": {"CH"},
    "CNY": {"CN"},
    "NZD": {"NZ"},
    "SEK": {"SE"},
    "NOK": {"NO"},
    "DKK": {"DK"},
}


def is_valid_currency(code: str) -> bool:
    """Return True if `code` is a supported ISO 4217 currency code."""
    if not isinstance(code, str):
        return False
    return code.strip().upper() in SUPPORTED_CURRENCIES


def home_countries_for(code: str) -> set[str]:
    """Return the known home countries for a currency, or an empty set if unknown."""
    return CURRENCY_HOME_COUNTRIES.get(code.strip().upper(), set())
