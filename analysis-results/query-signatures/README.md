# Predicate contexts of queried classes (`sec:templates`) and composition of Bio2RDF organic log2019

Groups schema-bearing queries by their predicate signature (the set of schema predicates in the
query) and relates class usage to signature frequency. A query is schema-bearing if it references
a schema predicate or a schema type in class position, using the coverage schemas (Bio2RDF 350
types + 191 predicates; Wikidata KG2017 103,355 types + 931 predicates). Also describes the
schema-less queries of Bio2RDF organic log2019 (composition paragraph in `sec:bio2rdfresults`).

Run (from the repo root; needs Node and `template_worker.js` in `~/.local/sparqljs-worker/`):
- `python3 KG-Usage-analysis/template_linkage.py both <Bio2RDF 2019 log CSV>`
- `python3 analysis-results/query-signatures/check_schemaless_examples.py <Bio2RDF 2019 log CSV>`
- `python3 analysis-results/query-signatures/compare_schema_rules.py bio2rdf <Bio2RDF 2019 log CSV>`
- `python3 analysis-results/query-signatures/compare_schema_rules.py wikidata`

Input: the Bio2RDF 2019 log (organic queries, selected and cleaned with
`Schema-coverage-method/sparql_log_preprocess.py`); the seven date-named Wikidata organic
interval logs in `data/logs/wikidata/` (see `REPRODUCIBILITY.md`); the schema files in
`generated-usage-metadata/bio2rdf-schema/` and `generated-usage-metadata/wikidata-schema/`.

Output (this folder):
- `template_linkage.log`: unique, valid and schema-bearing queries, signature counts,
  signatures covering 80% of queries, singleton signatures, top-10 signature shares, Spearman
  correlation and decile medians, for both KGs (`sec:templates`).
- `check_schemaless_examples.log`: the schema-less Bio2RDF organic queries by kind (default
  sample query, liveness checks, `no-such-*` test queries, label lookups) and the 20 most
  frequent schema-less texts (examples in the composition paragraph).
- `compare_schema_rules_bio2rdf.log`, `compare_schema_rules_wikidata.log`: the same queries
  under the earlier rule (any `*_vocabulary:` IRI; any `wdt:P` predicate or class-position `Q`
  item) and the current schema rule: queries and classes counted only under the earlier rule,
  and the IRIs responsible.

The number of schema-bearing Bio2RDF organic queries in the composition paragraph (764) uses the
coverage rule, where a type counts in any position; it is `schema_bearing_queries` in
`analysis-results/bio2rdf-preprocessing/bio2rdf2019_organic_summary.json`. The template analysis
counts a type only in class position (733).
