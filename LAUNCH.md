# Launch checklist

Target: public repo `packaging-epr-table` on the project's GitHub account, site on GitHub Pages
(`https://<account>.github.io/packaging-epr-table/`).

## Before the first push

- [x] `python -m epr.data` valid, `python -m pytest -q` and `node --test tests/js/` green.
- [x] `data/links.json`, `snapshot.json`, `events.json` committed (baseline 2026-12-03).
- [x] `_site/` and `dist/` are built in CI, not committed.

## Publish

1. Create the public repo with the API (`POST /user/repos`), push `main`.
2. Pages: source **GitHub Actions** (`POST /repos/{owner}/{repo}/pages` with `build_type: workflow`).
3. A push to `main` runs `pages.yml`. `links.yml` runs on Wednesdays.
4. `curl -sI https://<account>.github.io/packaging-epr-table/` returns 200 and `feed.xml` opens.
5. Open the issues in `ISSUES.md` with the label `good first issue`.

## Repo settings

- Description: "Packaging EPR in each EU country for small online sellers: register, authorised representative, thresholds and the cheapest official minimum fee, with sources."
- Topics: `epr`, `packaging`, `ppwr`, `ecommerce`, `etsy`, `open-data`, `eu`.
- Website: the Pages URL.

## Facts for posts (data of 2026-12-03)

- 27 EU countries; 8 researched, 19 skeletons.
- Official minimum fees found: DE 39 € (Lizenzero), AT 90 € (ARA; flat 150 € up to 1.5 t), BE 100 € (Fost Plus; 50 € with direct debit), FR 110 € HT (Citeo and Adelphe, below 10,000 units in 2026), NL 0 € below 50 t until ~2029. Sum for the 5: 339 €/year.
- ES (Ecoembes, Ecovidrio), IT (CONAI) and PL: no public minimum we could verify.
- Since 12 Aug 2026 (PPWR art. 45) a seller not established in a country needs an authorised representative there; its cost is not in the table.
- The figures quoted by consultancies differ from each other; the CI rejects them as data.
