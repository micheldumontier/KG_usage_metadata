# Bio2RDF 2019 log: agent classes and parsing counts (`tab:1`, `tab:2`)

Parses the Bio2RDF 2019 log per agent class with sparqljs. 7,427 entries have the user agent
`-` (the log's placeholder for a missing agent); they are classified as "none" and excluded from
the organic/robotic split.

Run (from the repo root):
`python3 Schema-coverage-method/sparql_log_preprocess.py --log <Bio2RDF 2019 log CSV>
--schema generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv
--agent {robotic|none} --parser sparqljs --out out/bio2rdf2019_{robotic|none}`

Input: the processed Bio2RDF 2019 log (CSV: query, domain, agent, timestamp; 3,880,960 rows,
21 malformed), the canonical Bio2RDF schema.

Output (this folder): `bio2rdf2019_robotic.log`, `bio2rdf2019_none.log` and the matching
`*_summary.json` — records, agent breakdown, unique, valid and invalid queries.

Note: the used-element counts in these files (`used_types`, `USE`, `schema_coverage_pct`) are
not valid: `load_schema` classified schema elements by the case of their first letter instead of
the file's `kind` column, so 19 types with lowercase names were missed. The query counts are
not affected.
