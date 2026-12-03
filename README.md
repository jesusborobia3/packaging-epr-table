# packaging-epr-table

An open table of what it takes for a small online seller to comply with packaging EPR in each EU country after the PPWR (12 Aug 2026): where to register, whether you need an authorised representative, the small-seller threshold and the **cheapest published minimum fee** of the compliance schemes (PROs). Each figure comes with its source and the date it was checked.

**This is data with sources. It is not legal advice.** Rules are changing (the authorised representative rule, national reforms). Always check the linked source before you act.

## Rules for the data

- One YAML file per country in `data/countries/<iso>.yaml`.
- A number or rule shown as data (fee, threshold, representative in force) needs an **official** source: ministry, register or the PRO's own page or PDF.
- Figures from consultancies or service sellers go under `unconfirmed` and are never shown as numbers.
- If a PRO does not publish a price, `min_fee_eur: null` and a link to its page.
- CI (`python -m epr.data`) rejects files that break these rules.

## Status (2026-12-03)

All 27 EU countries have a file. 8 are researched (`coverage: partial`); the other 19 are skeletons that only state the PPWR art. 45 rule and list what is missing. Adding one with official sources is a good first contribution.

| Country | Cheapest official minimum fee | Representative if not established |
|---|---|---|
| AT | ARA 90 € / year (flat fee 150 € up to 1.5 t) | Yes, since 2023 |
| BE | Fost Plus 100 € / year (50 € with direct debit) | From 12 Aug 2026 (PPWR art. 45) |
| DE | Lizenzero from 39 € / year; LUCID registration free | From 12 Aug 2026 (PPWR art. 45) |
| ES | No public price (Ecoembes) | From 12 Aug 2026 (PPWR art. 45) |
| FR | Citeo and Adelphe: 110 € HT flat fee below 10,000 units (2026) | Yes |
| IT | Not confirmed | From 12 Aug 2026 (PPWR art. 45) |
| NL | 0 € below 50,000 kg / year (until ~2029) | From 12 Aug 2026 (PPWR art. 45; Verpact role sheet) |
| PL | Not confirmed | Bill in progress |
| 19 others | Skeleton | From 12 Aug 2026 (PPWR art. 45) |

A Commission proposal and the Council position of 21 Oct 2026 would narrow the representative duty for sellers established in another Member State. It is not law yet, so it is listed under `unconfirmed`.

## Use

```sh
python -m venv .venv && .venv/bin/pip install pyyaml pytest
.venv/bin/python -m epr.data      # validates and writes dist/countries.json and dist/countries.csv
.venv/bin/python -m pytest -q
```

## License

Code: MIT. Data: CC BY 4.0.
