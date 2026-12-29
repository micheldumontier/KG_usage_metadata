# Bio2RDF 2013-era organic queries (archived)

Archived 2026-12-29: the analysis was removed from the paper. The organic queries were extracted by
`bio2rdf2013_log_compose.py` from raw 2013–2015 server logs that are not public, so the log period,
the composition table (`tab:bio2013comp`) and the release-period split cannot be verified; the
extraction keeps only GET requests and has no timestamps; and only 216 of the 61,628 unique organic
queries (0.4%) occur in the LSQ Bio2RDF All log2013, so the file is not an organic subset of the
log the paper analyses. The schema-version robustness check now uses the LSQ log itself
(`KG-Usage-analysis/bio2rdf2013_release_check.py`, `analysis-results/bio2rdf-release-check/`).

The scripts were moved here with their outputs; their paths still point to the old locations
(`KG-Usage-analysis/`, `analysis-results/bio2rdf-2013-organic/`), so they do not run from here
unchanged. `bio2rdf_split_organic_by_release.py` and `bio2rdf_coverage_vs_schema.py` belonged to
the old release-period analysis of these queries.

---

Organic (browser) queries from the raw 2013–2015 Bio2RDF server log, which, unlike the public
LSQ release, records user agents. Used for the 2013 organic coverage against the 2024 schema
(541 elements) and for the comparison with Bio2RDF organic log2019 at equal sampling effort
(§sec:bio2013, paragraph after `tab:bio2013comp`; Release-2/3 table, 2024-schema row).

Run (from the repository root):
- `python KG-Usage-analysis/bio2rdf2013_log_compose.py` — extracts the organic queries from the
  raw server log (expected at `~/data/bio2rdf.logs/bio2rdf.sparql.log.all/*.gz`; not public,
  not committed). Also produces `tab:bio2013comp`.
- `python KG-Usage-analysis/bio2rdf2013_organic_coverage.py` — coverage; reads the committed
  `organic_2013_queries.txt.gz`, so it runs without the raw log.
- `cd KG-Usage-analysis && python bio2rdf_organic_2013_vs_2019.py > ../analysis-results/bio2rdf-2013-organic/rarefaction_2013_vs_2019.txt`
  — rarefaction of the 2013 organic log to the 2019 organic effort, with a Monte Carlo interval.

Input: `organic_2013_queries.txt.gz`, `generated-usage-metadata/bio2rdf-schema/`,
`generated-usage-metadata/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv`

Output:
- `organic_2013_queries.txt.gz` — decoded organic queries (115,420; 61,628 unique).
- `bio2rdf2013_organic_used.csv` — used schema elements; `count` = query executions,
  `unique_queries` = valid unique queries referencing the element.
- `bio2rdf2013_organic_coverage.log` — console output of the coverage script: query counts, validity,
  failed queries by category (Virtuoso `define` pragma, other syntax errors, non-SPARQL text),
  coverage.
- `rarefaction_2013_vs_2019.txt` — equal-effort comparison.

Also: `coverage_vs_releases.log` — the whole 2013–2015 organic log against the 2024 schema, Release 2
and Release 3 (proposed new `tab:releases`; the old period split needs timestamps, which the extracted
queries do not have). Run, with the decompressed queries and one types/predicates file per schema
(2024: the `type`/`predicate` rows of `schema_elements_26subgraphs.csv`; releases:
`generated-usage-metadata/bio2rdf-schema-release{2,3}/r{2,3}_{types,predicates}.txt`):
`python KG-Usage-analysis/bio2rdf_coverage_vs_schema.py organic_2013_queries.txt <types> <preds> <label>`.
