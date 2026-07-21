"""
Generates a demo 5-year projection model (sample_model.xlsx) with
deliberately seeded errors, so the validator has something to catch.

Run:  python sample_model.py  ->  python model_validator.py sample_model.xlsx
"""

import pandas as pd

periods = ["2026E", "2027E", "2028E", "2029E", "2030E"]

revenue = [1000, 1150, 1323, 1521, 1749]
cogs = [-550, -633, -728, -836, -962]
opex = [-250, -287, -331, -380, -437]
ebitda = [r + c + o for r, c, o in zip(revenue, cogs, opex)]
da = [-40, -46, -53, -61, 0]
ebit = [e + d for e, d in zip(ebitda, da)]
ebit[2] += 25
interest = [-15, -15, -15, -15, -15]
ebt = [e + i for e, i in zip(ebit, interest)]
taxes = [round(-0.34 * x) if x > 0 else 0 for x in ebt]
taxes[1] = 0
net_income = [e + t for e, t in zip(ebt, taxes)]

capex = [-60, -69, -79, -91, -105]
ocf = [n - d for n, d in zip(net_income, da)]
fcf = [o + c for o, c in zip(ocf, capex)]

opening_cash = [100]
closing_cash = []
for f in fcf:
    closing_cash.append(opening_cash[-1] + f)
    opening_cash.append(closing_cash[-1])
opening_cash = opening_cash[:5]
opening_cash[3] += 30

assets = [900, 980, 1070, 1170, 1280]
equity = [500, 560, 630, 710, 800]
liabilities = [a - e for a, e in zip(assets, equity)]
liabilities[3] += 50

model = pd.DataFrame(
    {
        "Revenue": revenue, "COGS": cogs, "Opex": opex, "EBITDA": ebitda, "D&A": da,
        "EBIT": ebit, "Interest Expense": interest, "Taxes": taxes, "Net Income": net_income,
        "Capex": capex, "Operating Cash Flow": ocf, "Opening Cash": opening_cash,
        "Closing Cash": closing_cash, "Total Assets": assets,
        "Total Liabilities": liabilities, "Equity": equity,
    },
    index=periods,
).T

if __name__ == "__main__":
    model.to_excel("sample_model.xlsx")
    print("sample_model.xlsx generated.")
