# Bio2RDF Release 2 and Release 3 schemas

Purpose: schemas of two past Bio2RDF releases, used to check how the choice of schema version affects
the coverage of the 2013 queries (schema-version check in `sec:bio2rdfresults`) and for the Release 3
vocabulary adoption analysis (`KG-Usage-analysis/adoption_dynamics.py`). No SPARQL endpoint serves
these releases any more; the schemas are extracted from the per-dataset statistics files Bio2RDF
published with each release. Unlike the 2024 schema (`../bio2rdf-schema/`), they contain all
predicates and all instantiated types, not only predicates that link two vocabulary types.

Run (from the repository root, after downloading the statistics files of all dataset folders):
```
python3 KG-Schema-extractors/bio2rdf_release_schema.py <r2 statistics dir> generated-usage-metadata/bio2rdf-schema-release2/r2
python3 KG-Schema-extractors/bio2rdf_release_schema.py <r3 statistics dir> generated-usage-metadata/bio2rdf-schema-release3/r3
```

Input:
- Release 2: `https://download.bio2rdf.org/files/release/2/<dataset>/bio2rdf-<dataset>-statistics.nt.gz`
  (types from `dataset_vocabulary:has_type`, predicates from `dataset_vocabulary:has_predicate`;
  pubmed and wormbase have no statistics file)
- Release 3: `https://download.bio2rdf.org/files/release/3/<dataset>/bio2rdf-<dataset>-R3-statistics.nq`
  (VoID: types from the class partitions, predicates from the property partitions; 35 files, 311 MB)

Output:
- `r2_types.txt` (157), `r2_predicates.txt` (628): Release 2, 21 datasets with vocabulary; 782
  distinct elements, because three IRIs are both a type and a predicate
- `../bio2rdf-schema-release3/r3_types.txt` (351), `r3_predicates.txt` (1,744): Release 3, 30
  datasets with vocabulary; 2,095 elements
- `../bio2rdf-schema-release3/r3_predicates_linking_types.txt` (173): Release 3 predicates that link
  two Release 3 types (VoID class-predicate-class link sets), the rule of the 2024 schema. With
  `r3_types.txt` it is the Release 3 schema built like the 2024 schema (524 elements), used for the
  coverage of the Release 3-period queries. Release 2 lists too few class-predicate-class patterns
  for this rule.

The type and predicate lists of both releases are reproduced byte for byte by the commands above.
