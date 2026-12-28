# Wikidata utility ranking (Tables 18–20)

Ranks Wikidata types/predicates by 2017 query usage vs. by KG content (instances/triples), and
evaluates each ranking against 2018 query usage (nDCG@k, coverage@k, usage-weighted MRR), with
bootstrap confidence intervals for the type-coverage differences.

Run: `python3 KG-Usage-analysis/wd_utility_ranking.py` (types),
`python3 KG-Usage-analysis/wd_utility_predicates.py` (predicates),
`python3 KG-Usage-analysis/wd_utility_ci.py` (bootstrap CIs, 2,000 query-level resamples)

Input: TRAIN = Wikidata organic-int1-int2-int3 log2017 (2017-06-12 to 2017-09-03), TEST = Wikidata organic-int7
log2018 (2018-02-26 to 2018-03-25), from `data/logs/wikidata/`, `generated-usage-metadata/wikidata-schema/`,
`generated-usage-metadata/wikidata-supply/`

Output (this folder):
- `wd_utility_ranking.log`, `wd_utility_predicates.log` — run logs with the nDCG/coverage/MRR tables; the type log also lists the 10 largest and the 10 most-used classes, the predicate log the share of `wdt:` references outside the schema
- `wd_utility_ranking.csv`, `wd_utility_predicates.csv` — the same tables as CSV
- `wd_utility_ci.log` — point estimates (equal to `tab:utility`) and 95% CIs per k
- `wd_utility_ci.csv` — the same CIs as a table (usage, content-based, and their difference)
