# Wikidata preprocessing: parsing counts and used schema elements (`tab:1`, `tab:2`, `tab:4`, `tab:5`)

Cleans, deduplicates and parses the Wikidata query logs with sparqljs and extracts the used schema
elements per log, against the 2017 or 2018 Wikidata schema.

Run (from the repo root): `python3 KG-Usage-analysis/wd_coverage.py <mode>`

| Dataset | Mode | Summary |
|---|---|---|
| Wikidata organic-full log2017_kg2017 | `allorganic2017` | `wd_allorganic2017_summary.json` |
| Wikidata organic-full log2017_kg2018 | `allorganic2017` (second pass) | `wd_allorganic2017_kg2018_summary.json` |
| Wikidata organic-int1 log2017_kg2017 | `organic2017` | `wd_organic2017_summary.json` |
| Wikidata organic-int7 log2018_kg2018 | `organic2018` | `wd_organic2018_summary.json` |
| Wikidata robotic-int1 log2017_kg2017 | `robotic2017` | `wd_robotic2017_summary.json` |
| Wikidata robotic-int7 log2018_kg2018 | `robotic2018` | `wd_robotic2018_summary.json` |

Input: the Wikidata organic and all-agent interval logs (`data/logs/wikidata/`, see
`REPRODUCIBILITY.md`); `generated-usage-metadata/wikidata-schema/{types,preds}_{2017,2018}.txt`.

Output (this folder): `*_summary.json` — log files, entries, unique, failed and valid queries,
used types and predicates, schema size and coverage. The used elements with their counts are the
`Wikidata *_combined_schema_elements.csv` files in `generated-usage-metadata/`.
