from datetime import date
from collector import collect_for_date

class MapC:
    currencies = {"EUR","USD","JPY","GBP"}

    def __init__(self, rates):
        self.rates = rates

    def convert(self, amount, base, tgt, date):
        key = (base, tgt)
        if key not in self.rates:
            raise Exception("missing")
        return amount * self.rates[key]

def test_usd_cross_math():
    # EUR->USD=1.25, EUR->JPY=150, EUR->GBP=0.85
    rates = {("EUR","USD"):1.25, ("EUR","JPY"):150.0, ("EUR","GBP"):0.85}
    strict = MapC(rates)
    fb = MapC(rates)

    rows, meta = collect_for_date(date(2024, 1, 10), strict, fb, date(2024,1,1))

    # Find USD->JPY = 150 / 1.25 = 120
    usd_jpy = [r for r in rows if r["base_currency"]=="USD" and r["target_currency"]=="JPY"][0]
    assert float(usd_jpy["exchange_rate"]) == 120.0
