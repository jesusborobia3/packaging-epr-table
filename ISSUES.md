# Good first issues

Opened at launch with the label `good first issue`. Every number needs an official source (the PRO's own page or PDF, a ministry or a register), with the URL and the date you checked it. CI rejects anything else.

## 1. Italy: CONAI 2026 flat fees (needs a browser)

CONAI publishes simplified flat fees ("procedure semplificate" / "forfait") for small importers and online sellers. The 2026 PDF sits behind an Akamai bot wall, so the scripts here get "Access Denied". If you can open it in a browser, add the cheapest published option to `data/countries/it.yaml` under `pros` with `min_fee_eur`, the page number and the link.

## 2. Spain: Ecovidrio and the Ecoembes minimum

`data/countries/es.yaml` has `min_fee_eur: null` for Ecoembes and Ecovidrio because neither shows a minimum fee in a public page we could read. If either publishes a tariff guide (PDF) with a minimum or a flat fee for small producers, add it with the page number.

## 3. Germany: other dual systems

Only Lizenzero ("ab 39 Euro pro Jahr") is listed for Germany. Add the cheapest public offer of other dual systems or their resellers (for example Interzero, Grüner Punkt, Reclay, Noventiz, Landbell) if it is on their own site. Prices from comparison sites go under `unconfirmed`.

## 4. France: Léko 2027 tariff

Léko does not publish a public tariff, and a consultancy reported that its 2027 fee changed three times in October 2026. If Léko publishes an official 2027 grid, add it to `data/countries/fr.yaml`. Until then, leave it out.

## 5. Fill one skeleton country

19 countries (BG, CY, CZ, DK, EE, FI, GR, HR, HU, IE, LT, LU, LV, MT, PT, RO, SE, SI, SK) only state the PPWR art. 45 rule. Pick one you know and fill the `gaps` list: the official register, any small-producer threshold, the PROs and their published minimum fee. Change `coverage` to `partial`. One country per PR is fine.
