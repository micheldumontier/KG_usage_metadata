# Bio2RDF preprocessing: parsing counts and used schema elements (`tab:1`, `tab:2`, `tab:4`, `tab:5`)

Cleans, deduplicates and parses the Bio2RDF query logs with sparqljs and extracts the used schema
elements per log. In the 2019 log, 7,427 entries have the user agent `-` (no agent); they are
classified as "none" and excluded from the organic/robotic split and from the All row.

Run (from the repo root), with `S26 = generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv`
and `S17 = generated-usage-metadata/bio2rdf-schema/schema_elements_17subgraphs.csv`:

| Dataset | Command |
|---|---|
| Bio2RDF All log2013 | `python3 Schema-coverage-method/sparql_log_preprocess.py --log bio2rdf_23_lsq.csv --schema $S17 --agent all --parser sparqljs --out out/bio2rdf2013_all` |
| Bio2RDF All log2019 | `... --log <2019 log> --schema $S26 --agent known --parser sparqljs --out out/bio2rdf2019_known` |
| Bio2RDF robotic log2019 | `... --agent robotic ... --out out/bio2rdf2019_robotic` |
| Bio2RDF organic log2019 | `... --agent organic ... --out out/bio2rdf2019_organic` |

Input: the Bio2RDF 2019 log (`bio2rdf_sparql_logs_processed_01-2019_to_07-2021.csv`, see
`REPRODUCIBILITY.md`; query, domain, agent, timestamp); the Bio2RDF 2013 log extracted from LSQ
(`bio2rdf_23_lsq.csv`, columns text, timeStamp, 31,950,877 rows); the canonical schema files.

Output (this folder), per dataset:
- `*_summary.json` — records, agent breakdown, unique, valid and invalid queries, used types and
  predicates, coverage (`tab:2`, `tab:4`, `tab:5`); the organic summary also gives `schema_bearing_queries` (764 valid unique queries with
  at least one used schema element, composition paragraph in `sec:bio2rdfresults`)
- `*_used_schema_elements.csv` — used elements with the number of unique queries referencing each

Also: `bio2rdf2019_none_run15.log` and `bio2rdf2019_none_summary_run15.json` — the 7,427 entries
with agent `-` (1,870 unique, 115 invalid). Their used-element numbers are not valid (an earlier
version of `load_schema` classified 19 types as predicates); the query counts are.

The 2013 and 2019 summaries come from the script version of commit `e88f04f`; the organic
summary was rerun with the script of commit `7d79bdf`, which only adds `schema_bearing_queries`
(all other values and the used-element file are unchanged). It ran as an uploaded copy, so the
summary records commit `11a7619` with `script_modified_since_commit: true`. The 2013 summary
records an older commit with `script_modified_since_commit: true`, because the server ran an
uploaded copy of the script.

Also: `check_organic_invalid.py` / `check_organic_invalid.log` — why unique organic queries of the
2019 log fail to parse (§4.2 paragraph on invalid queries): of 4,439 failed, about 3,000 are not
SPARQL (mostly blog-comment spam), one is the string `/sparql` (30 entries), the rest are SPARQL
queries with syntax errors. Categories use the first word of the text, so counts are approximate.
Run: `python3 analysis-results/bio2rdf-preprocessing/check_organic_invalid.py <2019 log>`.

Also: `bio2rdf_parser_checks.log` — output of `python KG-Usage-analysis/bio2rdf_parser_checks.py <2019 log> 14`
(§4.3, text after `tab:2`): Virtuoso-specific features (`bif:contains` 97 + `OPTION(` 31 of 12,579 unique
organic queries; 7 and 0 of 1,038,488 robotic) and the validity agreement of sparqljs, RDFLib and
pyoxigraph (99.0–99.9% per pair; pyoxigraph cannot assess queries with `SERVICE`, left out of its pairs).
The `LIKE` count is not used: the pattern also matches the English word "like" in spam entries.
Needs rdflib with pyparsing >= 3.1.

Also: `check_organic_sources.py` / `check_organic_sources.log` — who sends the organic queries of the
2019 log (composition paragraph of `sec:bio2rdfresults`; diagnostic only, no query is reclassified).
For the 764 schema-bearing and the 7,376 schema-less valid organic queries: user agents, entries per
query, bursts (entries per agent and minute), and abstract query patterns. Schema-bearing: 120 agents,
73% sent once; 224 queries follow three patterns of an application comparing pairs of classes, which
use 10 schema elements, only one (`clinicaltrials_vocabulary:Event-Count`) not used by other organic
queries (coverage without them 113/541 = 20.9%). The end of the log holds the follow-up on the CSV
`out/bio2rdf2019_organic_schema_bearing_sources.csv` (one row per schema-bearing query; not in git).
Run: `python3 analysis-results/bio2rdf-preprocessing/check_organic_sources.py <2019 log>`.
