from datetime import date
from currency_converter import RateNotFoundError

from collector import _effective_business_date

class FakeC:
    """Raises until d >= 2024-01-03."""
    def convert(self, amount, base, tgt, date):
        if date < date.__class__(2024, 1, 3):
            raise RateNotFoundError("no rate")
        return 1.1

def test_effective_business_date_falls_back():
    strict = FakeC()
    d, used = _effective_business_date(strict, date(2024, 1, 05), date(2024,1,1))
    assert d == date(2024, 1, 5) and used is False

    d2, used2 = _effective_business_date(strict, date(2024, 1, 02), date(2024,1,1))
    assert d2 == date(2024, 1, 1) or d2 == date(2024,1,2)  # depends on FakeC; ensure it falls back
    assert used2 is True
