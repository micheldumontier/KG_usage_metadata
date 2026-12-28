# Bio2RDF class-position vs. value-position usage

Purpose: the Bio2RDF row of `tab:generality`: how many of the schema types used in
Bio2RDF organic log2019 are used at least once in class position (object of `rdf:type` /
`rdfs:subClassOf`, or subject of `rdfs:subClassOf` when the path starts with it; definition in
`sec:used`), and how many only in value position. Counted per unique query.

Run (repo root, on the server):

    python KG-Usage-analysis/bio2rdf_classvalue.py <bio2rdf_sparql_logs_processed_01-2019_to_07-2021.csv> organic

Input: the Bio2RDF 2019 log; `generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv`;
worker `Schema-coverage-method/sparqljs-worker/classvalue_worker_dbo.js` (deployed to
`~/.local/sparqljs-worker/`; the script sets `BASEIRI=http://bio2rdf.org/`).

Output:
- `bio2rdf_classvalue.log`: 12,579 unique / 8,140 valid queries; 59 used types, 52 (88.1%) in class
  position, 7 (11.9%) only in value position.
- `bio2rdf_classpos_organic2019_used.csv` (copied from `out/`; per type: unique queries referencing it,
  unique queries using it in class position).
