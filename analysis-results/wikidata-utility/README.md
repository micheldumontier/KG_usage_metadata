# Wikidata utility ranking (Tables 18–20)

Ranks Wikidata types/predicates by 2017 query usage vs. by KG content (instances/triples), and
evaluates each ranking against 2018 query usage (nDCG@k, coverage@k, usage-weighted MRR), with
bootstrap confidence intervals for the type-coverage differences.

Run: `python3 KG-Usage-analysis/wd_utility_ranking.py` (types),
`python3 KG-Usage-analysis/wd_utility_predicates.py` (predicates),
`python3 KG-Usage-analysis/wd_utility_ci.py` (bootstrap CIs, 2,000 query-level resamples)

Input: 2017 organic TRAIN logs + 2018 organic TEST log
(`data/logs/wikidata/int1_2017_organic.tsv.gz` etc.), `generated-usage-metadata/wikidata-schema/`,
`generated-usage-metadata/wikidata-supply/`

Output (this folder):
- `wd_utility_ranking.log`, `wd_utility_predicates.log` — run logs with the nDCG/coverage/MRR tables
- `wd_utility_ci.log` — point estimates (equal to `tab:utility`) and 95% CIs per k
- `wd_utility_ci.csv` — the same CIs as a table (usage, content-based, and their difference)
