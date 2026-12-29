# Bio2RDF All log2013: coverage against the contemporaneous Release 3 schema

Purpose: robustness check of the schema version for Bio2RDF All log2013 (LSQ, May 2013 to September
2014). The queries sent from August 2014, when the endpoint served Release 3, are measured against the
17-subgraph 2024 schema used in the paper and against the Release 3 schema built with the same rules
(types without `Resource`; only predicates that link two types). Release 2 cannot be built with these
rules (its statistics files list too few class-predicate-class patterns, and several datasets have no
statistics file), so the queries before July 2014 are not measured against their own release. July
2014, the month Release 3 was published, is left out.

Run (from the repository root, server; the first run parses the log, later runs read the saved parse):
```
python3 KG-Usage-analysis/bio2rdf2013_release_check.py <bio2rdf_23_lsq.csv>
```

Input:
- the LSQ log `bio2rdf_23_lsq.csv` (columns `text,timeStamp`; not in the repository)
- `generated-usage-metadata/bio2rdf-schema/schema_elements_{17,26}subgraphs.csv`
- `generated-usage-metadata/bio2rdf-schema-release2/r2_{types,predicates}.txt`
- `generated-usage-metadata/bio2rdf-schema-release3/r3_{types,predicates,predicates_linking_types}.txt`

Output:
- `bio2rdf2013_release_check.log`: per period (whole log, Release 2 period, Release 3 period) and
  schema, the used types, used predicates, used elements and coverage, and the share of referenced
  vocabulary IRIs present in each schema; then, per dataset, the vocabulary missing from each release.
  Main result (Release 3 period, 356,978 valid unique queries): 286 used elements, 72.41% of the
  17-subgraph schema (395); 307 used elements, 58.59% of the Release 3 schema built with the same rules
  (524). Checks: whole log against the 17-subgraph schema = run 21 (1,519,680 unique, 1,517,160 valid,
  313 elements, 79.24%).
- `bio2rdf2013_release_missing.csv`: every referenced vocabulary IRI missing from the release of its
  period (period, schema, dataset, IRI, role, valid unique queries).
- `out/bio2rdf2013_lsq_parsed.jsonl.gz` (server only, 28 MB): saved parse results.
