# Wikidata schema usage over equal-length intervals (`sec:equalintervals`, `tab:temporaltraj`)

Schema coverage, type-rank stability (Spearman), frequency change (Wilcoxon), and persistent
top-50 types across seven 28-day organic Wikidata intervals (June 2017 – March 2018), all
against the 2017 KG schema (TSE 104,286).

Run: `python3 KG-Usage-analysis/wd_temporal.py`

Input: the seven organic interval logs in `data/logs/wikidata/` (`int1_2017_organic.tsv.gz`,
`2017-07-10_2017-08-06_organic.tsv.gz`, … , `int7_2018_organic.tsv.gz`; see
`REPRODUCIBILITY.md`), `generated-usage-metadata/wikidata-schema/`

Output (this folder):
- `wd_temporal.log` — per-interval coverage, Spearman and Wilcoxon results, persistent top-50 types
- `wd_temporal_trajectory.csv` — per-interval queries, used types, used predicates, coverage
  (the script writes it to `out/`)
