# Bio2RDF schema (26 subgraphs) — Table 3

The canonical Bio2RDF schema (types + predicates) across all 26 subgraphs of the Bio2RDF
endpoint. `*_vocabulary:Resource` excluded.

Run: `python3 KG-Schema-extractors/build_bio2rdf_canonical_schema.py` (builds the canonical
files from `raw/` and reports whether they are identical to the committed files).
A fresh extraction: `python3 KG-Schema-extractors/schema_gnrator_Bio2RDF.py` (needs a live
Bio2RDF SPARQL endpoint; writes `all_classes.csv` and `schema.csv`).

Input (`raw/`, the original extraction):
- `all_classes.csv` — Query 1: classes of resources in each dataset graph (735 rows)
- `schema_patterns_26subgraphs.csv` — Query 2: Class1, Predicate, Class2 patterns (98,755 rows)

Output:
- `types_26subgraphs.txt` — 350 types (from `all_classes.csv`)
- `predicates_26subgraphs.txt` — 191 predicates (vocabulary predicates linking two Bio2RDF
  types in `schema_patterns_26subgraphs.csv`)
- `schema_elements_26subgraphs.csv` — both, with a `kind` column (541 elements)
- `schema_elements_17subgraphs.csv` — the 17 subgraphs with 2013 query logs (395 elements;
  TSE of Bio2RDF All log2013)
