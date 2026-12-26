# Contexts of queried schema types (`sec:templates`) and composition of Bio2RDF organic log2019

Groups schema-bearing queries by their predicate co-occurrence signature (the sorted set of
schema predicates in the query) and relates class usage to signature frequency. Also gives the
share of schema-less queries in Bio2RDF organic log2019 (paragraph "Composition of the Bio2RDF
organic log2019" in `sec:bio2rdfresults`).

Run: `python3 KG-Usage-analysis/template_linkage.py both <Bio2RDF 2019 log CSV>`

Input: the processed Bio2RDF 2019 log (organic queries, selected and cleaned with
`Schema-coverage-method/sparql_log_preprocess.py`); the seven date-named Wikidata organic
interval logs in `data/logs/wikidata/` (see `REPRODUCIBILITY.md`).

Output (this folder): `template_linkage.log` — unique/valid/schema-bearing queries, signature
counts, signatures covering 80% of queries, singleton signatures, top-10 signature shares,
Spearman correlation and decile medians, for both KGs.
